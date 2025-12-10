"""
Core Claude Skills Framework

This module provides the foundation for creating and executing Claude skills
specifically designed for Senior Engineering Managers.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Handles team performance and business data

Dependencies:
- pydantic: Data validation and settings
- asyncio: Asynchronous execution
- rich: Console output formatting

Security Notes:
- All skill data is encrypted at rest
- API tokens stored in OS keychain
- Audit logging for all executions
"""

from .skill_base import SkillBase, SkillResult, SkillError, ExecutionContext, SkillCategory
from .skill_manager import SkillManager
from .config import Settings, get_settings

__version__ = "1.0.0"
__author__ = "Engineering Management Tools Team"

# Export public interface
__all__ = [
    "SkillBase",
    "SkillResult",
    "SkillError",
    "ExecutionContext",
    "SkillCategory",
    "SkillManager",
    "Settings",
    "get_settings"
]