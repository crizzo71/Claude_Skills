"""
Base classes for Claude Skills

Provides the foundation for creating management-focused skills with
consistent interfaces, error handling, and security measures.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Base classes handle sensitive data

Security Notes:
- All skill inputs are validated and sanitized
- Execution context includes user permissions
- Results are filtered based on access levels
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from enum import Enum
import logging
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class SkillCategory(str, Enum):
    """Categories of management skills."""
    TEAM_PERFORMANCE = "team_performance"
    CODE_QUALITY = "code_quality"
    PROJECT_PLANNING = "project_planning"
    ARCHITECTURE_REVIEW = "architecture_review"
    CROSS_TEAM_COORDINATION = "cross_team_coordination"
    CALENDAR_ANALYTICS = "calendar_analytics"


class SecurityLevel(str, Enum):
    """Security levels for skill execution."""
    PUBLIC = "public"          # Non-sensitive data only
    INTERNAL = "internal"      # Internal team data
    CONFIDENTIAL = "confidential"  # Performance and strategic data
    RESTRICTED = "restricted"  # Highly sensitive executive data


class SkillResult(BaseModel):
    """Standard result format for all skills."""

    skill_name: str = Field(..., description="Name of the executed skill")
    category: SkillCategory = Field(..., description="Skill category")
    success: bool = Field(..., description="Whether execution succeeded")
    data: Dict[str, Any] = Field(default_factory=dict, description="Result data")
    insights: List[str] = Field(default_factory=list, description="Key insights")
    recommendations: List[str] = Field(default_factory=list, description="Action items")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Execution timestamp")
    execution_time_ms: Optional[int] = Field(None, description="Execution time in milliseconds")
    security_level: SecurityLevel = Field(SecurityLevel.INTERNAL, description="Data sensitivity level")

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SkillError(Exception):
    """Custom exception for skill execution errors."""

    def __init__(
        self,
        message: str,
        skill_name: str,
        category: Optional[SkillCategory] = None,
        error_code: Optional[str] = None
    ):
        super().__init__(message)
        self.message = message
        self.skill_name = skill_name
        self.category = category
        self.error_code = error_code
        self.timestamp = datetime.utcnow()

        # Log security-relevant errors
        if error_code and error_code.startswith("AUTH"):
            logger.security_warning(f"Authentication error in skill {skill_name}: {message}")


class ExecutionContext(BaseModel):
    """Context information for skill execution."""

    user_id: str = Field(..., description="Executing user identifier")
    user_role: str = Field(..., description="User role for permission checking")
    team_ids: List[str] = Field(default_factory=list, description="Accessible team IDs")
    organization_id: str = Field(..., description="Organization context")
    permissions: List[str] = Field(default_factory=list, description="User permissions")
    request_id: str = Field(..., description="Unique request identifier for tracing")

    @validator('user_id')
    def validate_user_id(cls, v):
        """Ensure user ID is not empty."""
        if not v or not v.strip():
            raise ValueError("User ID cannot be empty")
        return v.strip()


class SkillBase(ABC):
    """
    Base class for all Claude skills.

    Provides consistent interface, security, and error handling
    for management-focused skills.
    """

    def __init__(self, name: str, category: SkillCategory, security_level: SecurityLevel = SecurityLevel.INTERNAL):
        self.name = name
        self.category = category
        self.security_level = security_level
        self.logger = logging.getLogger(f"skills.{name}")

        # Audit log skill instantiation
        self.logger.info(f"Skill {name} instantiated with security level {security_level.value}")

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of what this skill does."""
        pass

    @property
    @abstractmethod
    def required_permissions(self) -> List[str]:
        """List of permissions required to execute this skill."""
        pass

    @property
    @abstractmethod
    def required_integrations(self) -> List[str]:
        """List of external integrations required (git, jira, slack, etc.)."""
        pass

    def validate_permissions(self, context: ExecutionContext) -> bool:
        """
        Validate user has required permissions.

        Args:
            context: Execution context with user permissions

        Returns:
            True if user has all required permissions
        """
        missing_permissions = set(self.required_permissions) - set(context.permissions)
        if missing_permissions:
            self.logger.warning(
                f"User {context.user_id} missing permissions: {missing_permissions} for skill {self.name}"
            )
            return False
        return True

    def validate_inputs(self, **kwargs) -> Dict[str, Any]:
        """
        Validate and sanitize input parameters.

        Args:
            **kwargs: Input parameters to validate

        Returns:
            Validated and sanitized parameters

        Raises:
            SkillError: If validation fails
        """
        # Default implementation - override in subclasses
        return kwargs

    @abstractmethod
    async def execute(self, context: ExecutionContext, **kwargs) -> SkillResult:
        """
        Execute the skill with given context and parameters.

        Args:
            context: Execution context with user and permissions
            **kwargs: Skill-specific parameters

        Returns:
            SkillResult with execution results

        Raises:
            SkillError: If execution fails
        """
        pass

    async def execute_safe(self, context: ExecutionContext, **kwargs) -> SkillResult:
        """
        Safe execution wrapper with permission checking and error handling.

        Args:
            context: Execution context
            **kwargs: Skill parameters

        Returns:
            SkillResult with execution results or error information
        """
        start_time = datetime.utcnow()

        try:
            # Security: Validate user permissions
            if not self.validate_permissions(context):
                raise SkillError(
                    f"Insufficient permissions for skill {self.name}",
                    self.name,
                    self.category,
                    "AUTH_INSUFFICIENT_PERMISSIONS"
                )

            # Validate and sanitize inputs
            validated_inputs = self.validate_inputs(**kwargs)

            # Audit log execution start
            self.logger.info(
                f"Starting skill execution: {self.name} for user {context.user_id} "
                f"with request ID {context.request_id}"
            )

            # Execute the skill
            result = await self.execute(context, **validated_inputs)

            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            result.execution_time_ms = int(execution_time)

            # Audit log successful execution
            self.logger.info(
                f"Skill execution completed: {self.name} in {execution_time:.0f}ms "
                f"for user {context.user_id}"
            )

            return result

        except SkillError as e:
            # Re-raise skill errors with timing information
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            self.logger.error(
                f"Skill execution failed: {self.name} after {execution_time:.0f}ms "
                f"for user {context.user_id}: {e.message}"
            )
            raise

        except Exception as e:
            # Convert unexpected errors to SkillError
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            error_msg = f"Unexpected error in skill {self.name}: {str(e)}"

            self.logger.error(
                f"Unexpected skill error: {self.name} after {execution_time:.0f}ms "
                f"for user {context.user_id}: {error_msg}"
            )

            raise SkillError(
                error_msg,
                self.name,
                self.category,
                "UNEXPECTED_ERROR"
            )

    def get_schema(self) -> Dict[str, Any]:
        """
        Get JSON schema for this skill's parameters.

        Returns:
            JSON schema describing expected parameters
        """
        return {
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "security_level": self.security_level.value,
            "required_permissions": self.required_permissions,
            "required_integrations": self.required_integrations,
            "parameters": self._get_parameter_schema()
        }

    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Override in subclasses to provide parameter schema."""
        return {
            "type": "object",
            "properties": {},
            "required": []
        }