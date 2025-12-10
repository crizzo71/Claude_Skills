"""
Skill Manager - Central coordinator for Claude Skills

Handles skill discovery, registration, execution, and lifecycle management
with enterprise security and monitoring.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Manages skill execution and user permissions

Security Notes:
- All skill executions are audited
- Permission validation before execution
- Resource limits enforced
- Concurrent execution monitoring
"""

import asyncio
import importlib
import inspect
from datetime import datetime
from typing import Dict, List, Optional, Type, Any
from pathlib import Path
import logging

from .skill_base import SkillBase, SkillResult, SkillError, ExecutionContext, SkillCategory
from .config import get_settings

logger = logging.getLogger(__name__)


class SkillRegistry:
    """Registry for managing available skills."""

    def __init__(self):
        self._skills: Dict[str, Type[SkillBase]] = {}
        self._skill_instances: Dict[str, SkillBase] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}

    def register(self, skill_class: Type[SkillBase], override: bool = False) -> None:
        """
        Register a skill class.

        Args:
            skill_class: Skill class to register
            override: Whether to override existing registration

        Raises:
            ValueError: If skill already registered and override=False
        """
        # Validate skill class
        if not issubclass(skill_class, SkillBase):
            raise ValueError(f"Skill {skill_class.__name__} must inherit from SkillBase")

        # Create temporary instance to get metadata
        temp_instance = skill_class(
            name=getattr(skill_class, '_default_name', skill_class.__name__.lower()),
            category=getattr(skill_class, '_default_category', SkillCategory.TEAM_PERFORMANCE)
        )

        skill_name = temp_instance.name

        # Check for existing registration
        if skill_name in self._skills and not override:
            raise ValueError(f"Skill '{skill_name}' already registered")

        # Register the skill
        self._skills[skill_name] = skill_class
        self._metadata[skill_name] = {
            "name": skill_name,
            "class": skill_class.__name__,
            "category": temp_instance.category,
            "description": temp_instance.description,
            "security_level": temp_instance.security_level,
            "required_permissions": temp_instance.required_permissions,
            "required_integrations": temp_instance.required_integrations,
            "registered_at": datetime.utcnow()
        }

        logger.info(f"Registered skill: {skill_name} ({skill_class.__name__})")

    def unregister(self, skill_name: str) -> None:
        """Unregister a skill."""
        if skill_name in self._skills:
            del self._skills[skill_name]
        if skill_name in self._skill_instances:
            del self._skill_instances[skill_name]
        if skill_name in self._metadata:
            del self._metadata[skill_name]

        logger.info(f"Unregistered skill: {skill_name}")

    def get_skill(self, skill_name: str) -> Optional[SkillBase]:
        """
        Get skill instance by name.

        Args:
            skill_name: Name of skill to retrieve

        Returns:
            Skill instance or None if not found
        """
        if skill_name not in self._skills:
            return None

        # Create instance if not cached
        if skill_name not in self._skill_instances:
            skill_class = self._skills[skill_name]
            metadata = self._metadata[skill_name]

            self._skill_instances[skill_name] = skill_class(
                name=metadata["name"],
                category=metadata["category"],
                security_level=metadata["security_level"]
            )

        return self._skill_instances[skill_name]

    def list_skills(self, category: Optional[SkillCategory] = None) -> List[Dict[str, Any]]:
        """
        List registered skills with metadata.

        Args:
            category: Optional category filter

        Returns:
            List of skill metadata dictionaries
        """
        skills = []
        for name, metadata in self._metadata.items():
            if category is None or metadata["category"] == category:
                skills.append(metadata.copy())

        return sorted(skills, key=lambda x: x["name"])

    def get_skills_by_integration(self, integration: str) -> List[str]:
        """
        Get skills that require a specific integration.

        Args:
            integration: Integration name (git, jira, slack, etc.)

        Returns:
            List of skill names
        """
        matching_skills = []
        for name, metadata in self._metadata.items():
            if integration in metadata["required_integrations"]:
                matching_skills.append(name)

        return matching_skills


class SkillManager:
    """
    Central manager for skill execution and lifecycle.

    Handles skill discovery, registration, execution coordination,
    and resource management with security controls.
    """

    def __init__(self):
        self.settings = get_settings()
        self.registry = SkillRegistry()
        self._active_executions: Dict[str, asyncio.Task] = {}
        self._execution_history: List[Dict[str, Any]] = []

        # Load built-in skills
        self._load_builtin_skills()

    def _load_builtin_skills(self) -> None:
        """Load skills from the skills directory."""
        skills_dir = self.settings.skills_dir

        if not skills_dir.exists():
            logger.warning(f"Skills directory not found: {skills_dir}")
            return

        # Discover Python files in skills directory
        skill_files = list(skills_dir.glob("**/*.py"))
        loaded_count = 0

        for skill_file in skill_files:
            if skill_file.name.startswith("_"):
                continue  # Skip private files

            try:
                # Load module from file
                module_name = f"skills.{skill_file.stem}"
                spec = importlib.util.spec_from_file_location(module_name, skill_file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                # Find skill classes in module
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and
                        issubclass(obj, SkillBase) and
                        obj != SkillBase):

                        self.registry.register(obj)
                        loaded_count += 1

            except Exception as e:
                logger.error(f"Failed to load skill from {skill_file}: {e}")

        logger.info(f"Loaded {loaded_count} skills from {len(skill_files)} files")

    async def execute_skill(
        self,
        skill_name: str,
        context: ExecutionContext,
        **kwargs
    ) -> SkillResult:
        """
        Execute a skill with proper resource management and monitoring.

        Args:
            skill_name: Name of skill to execute
            context: Execution context with user and permissions
            **kwargs: Skill-specific parameters

        Returns:
            SkillResult with execution results

        Raises:
            SkillError: If skill not found or execution fails
        """
        # Resource limit check
        if len(self._active_executions) >= self.settings.max_concurrent_executions:
            raise SkillError(
                f"Maximum concurrent executions ({self.settings.max_concurrent_executions}) reached",
                skill_name,
                error_code="RESOURCE_LIMIT_EXCEEDED"
            )

        # Get skill instance
        skill = self.registry.get_skill(skill_name)
        if not skill:
            raise SkillError(
                f"Skill '{skill_name}' not found",
                skill_name,
                error_code="SKILL_NOT_FOUND"
            )

        # Check integration requirements
        missing_integrations = self._check_integrations(skill.required_integrations)
        if missing_integrations:
            raise SkillError(
                f"Required integrations not configured: {missing_integrations}",
                skill_name,
                error_code="INTEGRATION_MISSING"
            )

        # Create execution task with timeout
        execution_id = f"{skill_name}_{context.request_id}_{datetime.utcnow().timestamp()}"

        try:
            # Start execution with timeout
            execution_task = asyncio.create_task(
                asyncio.wait_for(
                    skill.execute_safe(context, **kwargs),
                    timeout=self.settings.skill_timeout_seconds
                )
            )

            self._active_executions[execution_id] = execution_task

            # Audit log execution start
            logger.info(
                f"Started skill execution: {skill_name} (ID: {execution_id}) "
                f"for user {context.user_id}"
            )

            # Wait for completion
            result = await execution_task

            # Record execution history
            self._record_execution(execution_id, skill_name, context, result, None)

            return result

        except asyncio.TimeoutError:
            error = SkillError(
                f"Skill execution timed out after {self.settings.skill_timeout_seconds} seconds",
                skill_name,
                error_code="EXECUTION_TIMEOUT"
            )
            self._record_execution(execution_id, skill_name, context, None, error)
            raise error

        except Exception as e:
            self._record_execution(execution_id, skill_name, context, None, e)
            raise

        finally:
            # Clean up active execution tracking
            if execution_id in self._active_executions:
                del self._active_executions[execution_id]

    def _check_integrations(self, required: List[str]) -> List[str]:
        """Check which required integrations are missing."""
        active_integrations = self.settings.get_active_integrations()
        return [integration for integration in required if integration not in active_integrations]

    def _record_execution(
        self,
        execution_id: str,
        skill_name: str,
        context: ExecutionContext,
        result: Optional[SkillResult],
        error: Optional[Exception]
    ) -> None:
        """Record skill execution in history for monitoring."""
        execution_record = {
            "execution_id": execution_id,
            "skill_name": skill_name,
            "user_id": context.user_id,
            "timestamp": datetime.utcnow(),
            "success": error is None,
            "execution_time_ms": getattr(result, 'execution_time_ms', None) if result else None,
            "error_code": getattr(error, 'error_code', None) if error else None
        }

        self._execution_history.append(execution_record)

        # Keep only recent history (last 1000 executions)
        if len(self._execution_history) > 1000:
            self._execution_history = self._execution_history[-1000:]

    def get_skill_info(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a skill."""
        skill = self.registry.get_skill(skill_name)
        if not skill:
            return None

        return {
            **self.registry._metadata[skill_name],
            "schema": skill.get_schema(),
            "integration_status": self._check_integrations(skill.required_integrations)
        }

    def list_skills(self, category: Optional[SkillCategory] = None) -> List[Dict[str, Any]]:
        """List available skills with status information."""
        skills = self.registry.list_skills(category)

        # Add status information
        for skill in skills:
            skill_name = skill["name"]
            skill["integration_status"] = self._check_integrations(
                skill["required_integrations"]
            )
            skill["available"] = len(skill["integration_status"]) == 0

        return skills

    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics for monitoring."""
        if not self._execution_history:
            return {"total_executions": 0}

        total_executions = len(self._execution_history)
        successful_executions = sum(1 for r in self._execution_history if r["success"])

        # Calculate average execution time
        execution_times = [
            r["execution_time_ms"] for r in self._execution_history
            if r["execution_time_ms"] is not None
        ]
        avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0

        # Count executions by skill
        skill_counts = {}
        for record in self._execution_history:
            skill_name = record["skill_name"]
            skill_counts[skill_name] = skill_counts.get(skill_name, 0) + 1

        return {
            "total_executions": total_executions,
            "successful_executions": successful_executions,
            "success_rate": successful_executions / total_executions * 100,
            "average_execution_time_ms": avg_execution_time,
            "active_executions": len(self._active_executions),
            "skill_usage": skill_counts,
            "recent_executions": self._execution_history[-10:]  # Last 10 executions
        }