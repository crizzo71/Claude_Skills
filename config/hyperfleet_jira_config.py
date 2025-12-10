"""
HyperFleet JIRA Configuration

Red Hat-specific JIRA configuration for the HyperFleet project at
https://issues.redhat.com/projects/HYPERFLEET

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Contains Red Hat JIRA configuration

Security Notes:
- All credentials stored in OS keyring
- No hardcoded passwords or tokens
- Red Hat SSO integration considerations
"""

from typing import Dict, List, Any
import keyring
import logging

logger = logging.getLogger(__name__)


class HyperFleetJiraConfig:
    """Configuration specific to HyperFleet project at Red Hat."""

    # Red Hat JIRA instance
    BASE_URL = "https://issues.redhat.com"
    PROJECT_KEY = "HYPERFLEET"  # HCM Hyperfleet project key
    PROJECT_NAME = "HCM Hyperfleet"

    # HyperFleet-specific custom field mappings
    # Note: These IDs need to be verified in your actual JIRA instance
    CUSTOM_FIELDS = {
        "activity_type": "customfield_12345",  # Verify actual field ID
        "story_points": "customfield_10004",   # Verify actual field ID
        "epic_link": "customfield_10014",      # Verify actual field ID
        "sprint": "customfield_10020",         # Verify actual field ID
        "team": "customfield_12346",           # Verify actual field ID
        "component": "component",              # Standard field
        "security_level": "security",          # Standard field
    }

    # HyperFleet team structure
    TEAM_STRUCTURE = {
        "hyperfleet_core": {
            "description": "Core HyperFleet development team",
            "leads": [],  # Add your team leads
            "members": []  # Add your team members
        },
        "hyperfleet_qa": {
            "description": "HyperFleet quality assurance team",
            "leads": [],
            "members": []
        },
        "hyperfleet_ops": {
            "description": "HyperFleet operations and SRE team",
            "leads": [],
            "members": []
        }
    }

    # HyperFleet activity types for capacity analysis
    ACTIVITY_TYPES = {
        "feature_development": {
            "category": "proactive",
            "description": "New feature development work",
            "examples": ["New APIs", "UI enhancements", "Platform features"]
        },
        "bug_fixes": {
            "category": "reactive",
            "description": "Bug fixes and defect resolution",
            "examples": ["Critical bugs", "Customer-reported issues"]
        },
        "technical_debt": {
            "category": "proactive",
            "description": "Technical debt and refactoring",
            "examples": ["Code cleanup", "Architecture improvements", "Performance optimization"]
        },
        "security_compliance": {
            "category": "reactive",
            "description": "Security and compliance work",
            "examples": ["Vulnerability fixes", "Security audits", "Compliance updates"]
        },
        "infrastructure": {
            "category": "proactive",
            "description": "Infrastructure and tooling improvements",
            "examples": ["CI/CD improvements", "Deployment automation", "Monitoring"]
        },
        "support_maintenance": {
            "category": "reactive",
            "description": "Customer support and maintenance",
            "examples": ["Customer escalations", "Production issues", "Documentation updates"]
        }
    }

    # HyperFleet-specific JQL templates
    JQL_TEMPLATES = {
        "current_work": "project = HYPERFLEET AND status = 'In Progress'",

        "team_capacity": "project = HYPERFLEET AND status = 'In Progress' AND assignee is not EMPTY",

        "unassigned_work": "project = HYPERFLEET AND assignee is EMPTY AND status not in (Resolved, Closed)",

        "critical_items": "project = HYPERFLEET AND priority in (Blocker, Critical) AND status not in (Resolved, Closed)",

        "recent_bugs": "project = HYPERFLEET AND issuetype = Bug AND created >= -{days}d",

        "overdue_items": "project = HYPERFLEET AND due < now() AND status not in (Resolved, Closed)",

        "sprint_work": "project = HYPERFLEET AND sprint in openSprints()",

        "backlog_items": "project = HYPERFLEET AND status = 'To Do' ORDER BY priority DESC",

        "security_items": "project = HYPERFLEET AND (priority = Critical OR issuetype = 'Security Bug' OR summary ~ 'CVE') AND status not in (Resolved, Closed)",

        "quarterly_work": "project = HYPERFLEET AND fixVersion in ({versions})",

        "component_work": "project = HYPERFLEET AND component = '{component}' AND status not in (Resolved, Closed)",

        "epic_progress": "project = HYPERFLEET AND 'Epic Link' = {epic_key}",

        "recent_updates": "project = HYPERFLEET AND updated >= -{days}d ORDER BY updated DESC"
    }

    # HyperFleet issue type hierarchy
    ISSUE_HIERARCHY = {
        "strategic": ["Epic", "Initiative"],
        "delivery": ["Story", "Task", "Sub-task"],
        "quality": ["Bug", "Test"],
        "security": ["Security Bug", "Vulnerability"]
    }

    # Priority mapping for HyperFleet
    PRIORITY_MAPPING = {
        "Blocker": {
            "level": 1,
            "sla_hours": 4,
            "escalation": True,
            "description": "Critical system outage or security issue"
        },
        "Critical": {
            "level": 2,
            "sla_hours": 24,
            "escalation": True,
            "description": "Major functionality broken or high-impact issue"
        },
        "Major": {
            "level": 3,
            "sla_hours": 72,
            "escalation": False,
            "description": "Important feature not working as expected"
        },
        "Normal": {
            "level": 4,
            "sla_hours": 168,  # 1 week
            "escalation": False,
            "description": "Standard priority work"
        },
        "Minor": {
            "level": 5,
            "sla_hours": 336,  # 2 weeks
            "escalation": False,
            "description": "Low priority enhancement or minor issue"
        }
    }

    @classmethod
    def get_jql_query(cls, template_name: str, **kwargs) -> str:
        """Get a JQL query from template with parameter substitution."""

        if template_name not in cls.JQL_TEMPLATES:
            raise ValueError(f"Unknown JQL template: {template_name}")

        template = cls.JQL_TEMPLATES[template_name]

        # Substitute parameters
        try:
            return template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing parameter for JQL template {template_name}: {e}")

    @classmethod
    def get_credentials(cls) -> Dict[str, str]:
        """Get JIRA credentials from keyring."""
        try:
            username = keyring.get_password("claude-skills-redhat", "jira_username")
            password = keyring.get_password("claude-skills-redhat", "jira_password")

            if not username or not password:
                logger.warning("JIRA credentials not found in keyring")
                return {}

            return {
                "server": cls.BASE_URL,
                "username": username,
                "password": password
            }
        except Exception as e:
            logger.error(f"Failed to retrieve JIRA credentials: {e}")
            return {}

    @classmethod
    def set_credentials(cls, username: str, password: str) -> bool:
        """Store JIRA credentials in keyring securely."""
        try:
            keyring.set_password("claude-skills-redhat", "jira_username", username)
            keyring.set_password("claude-skills-redhat", "jira_password", password)
            logger.info("JIRA credentials stored successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to store JIRA credentials: {e}")
            return False

    @classmethod
    def get_custom_field_id(cls, field_name: str) -> str:
        """Get custom field ID for HyperFleet project."""
        return cls.CUSTOM_FIELDS.get(field_name, "")

    @classmethod
    def get_activity_type_category(cls, activity_type: str) -> str:
        """Get category (proactive/reactive) for an activity type."""
        for activity, config in cls.ACTIVITY_TYPES.items():
            if activity.lower() in activity_type.lower():
                return config.get("category", "unknown")
        return "unknown"

    @classmethod
    def get_priority_level(cls, priority: str) -> int:
        """Get numeric priority level for sorting."""
        return cls.PRIORITY_MAPPING.get(priority, {}).get("level", 999)

    @classmethod
    def get_sla_hours(cls, priority: str) -> int:
        """Get SLA hours for a priority level."""
        return cls.PRIORITY_MAPPING.get(priority, {}).get("sla_hours", 168)

    @classmethod
    def requires_escalation(cls, priority: str) -> bool:
        """Check if priority requires management escalation."""
        return cls.PRIORITY_MAPPING.get(priority, {}).get("escalation", False)

    @classmethod
    def get_team_members(cls, team_name: str) -> List[str]:
        """Get team member list for a specific HyperFleet team."""
        team_config = cls.TEAM_STRUCTURE.get(team_name, {})
        leads = team_config.get("leads", [])
        members = team_config.get("members", [])
        return leads + members

    @classmethod
    def validate_configuration(cls) -> Dict[str, bool]:
        """Validate HyperFleet JIRA configuration."""
        validation_results = {}

        # Check credentials
        creds = cls.get_credentials()
        validation_results["credentials"] = bool(creds.get("username") and creds.get("password"))

        # Check custom field mappings
        validation_results["custom_fields"] = bool(cls.CUSTOM_FIELDS)

        # Check team structure
        validation_results["team_structure"] = bool(cls.TEAM_STRUCTURE)

        # Check JQL templates
        validation_results["jql_templates"] = bool(cls.JQL_TEMPLATES)

        return validation_results

    @classmethod
    def get_management_queries(cls) -> Dict[str, str]:
        """Get management-focused JQL queries for HyperFleet."""
        return {
            "team_workload": cls.get_jql_query("team_capacity"),
            "critical_issues": cls.get_jql_query("critical_items"),
            "unassigned_work": cls.get_jql_query("unassigned_work"),
            "overdue_items": cls.get_jql_query("overdue_items"),
            "security_concerns": cls.get_jql_query("security_items"),
            "recent_activity": cls.get_jql_query("recent_updates", days=7)
        }

    @classmethod
    def get_capacity_analysis_queries(cls) -> Dict[str, str]:
        """Get capacity analysis queries for different time periods."""
        return {
            "current_sprint": cls.get_jql_query("sprint_work"),
            "this_week": cls.get_jql_query("recent_updates", days=7),
            "this_month": cls.get_jql_query("recent_updates", days=30),
            "this_quarter": cls.get_jql_query("recent_updates", days=90)
        }

    @classmethod
    def get_reporting_config(cls) -> Dict[str, Any]:
        """Get reporting configuration for HyperFleet dashboards."""
        return {
            "refresh_interval": 300,  # 5 minutes
            "cache_duration": 900,    # 15 minutes
            "max_results": 1000,
            "export_formats": ["json", "csv", "excel"],
            "dashboard_panels": [
                "team_capacity",
                "sprint_progress",
                "critical_issues",
                "security_status",
                "quarterly_goals"
            ]
        }


# Utility functions for HyperFleet JIRA operations
def setup_hyperfleet_jira_cli():
    """Setup instructions for JIRA CLI with Red Hat instance."""

    setup_instructions = """
    # HyperFleet JIRA CLI Setup Instructions

    ## 1. Install jira-cli
    npm install -g @atlassian/jira-cli
    # OR
    brew install jira-cli

    ## 2. Configure for Red Hat JIRA
    jira config set server https://issues.redhat.com
    jira config set username YOUR_USERNAME@redhat.com

    ## 3. Authenticate (use API token for security)
    # Generate API token at: https://issues.redhat.com/secure/ViewProfile.jspa?selectedTab=com.atlassian.pats.pats-plugin:jira-user-personal-access-tokens
    jira config set password YOUR_API_TOKEN

    ## 4. Test connection
    jira project list

    ## 5. Verify HyperFleet access
    jira issue list -q "project = HYPERFLEET" --limit 5

    ## 6. Store credentials securely in Claude Skills
    python -c "
    from config.hyperfleet_jira_config import HyperFleetJiraConfig
    HyperFleetJiraConfig.set_credentials('your.username@redhat.com', 'your_api_token')
    "
    """

    return setup_instructions


def get_hyperfleet_custom_fields():
    """Instructions for finding custom field IDs in Red Hat JIRA."""

    instructions = """
    # Finding HyperFleet Custom Field IDs

    ## Method 1: JIRA REST API
    curl -u username:token "https://issues.redhat.com/rest/api/2/field" | jq '.[] | select(.custom==true) | {name, id}'

    ## Method 2: JIRA Web UI
    1. Go to https://issues.redhat.com/projects/HYPERFLEET
    2. Click any issue
    3. Press F12 to open developer tools
    4. Look at the HTML for custom field names like "customfield_12345"

    ## Method 3: Issue JSON
    jira issue get HYPERFLEET-1 --raw | jq '.fields | keys | map(select(startswith("customfield")))'

    ## Common Red Hat Custom Fields (update with actual IDs):
    - Story Points: customfield_10004
    - Epic Link: customfield_10014
    - Sprint: customfield_10020
    - Team: customfield_12346 (if exists)
    - Activity Type: customfield_12345 (if exists)
    """

    return instructions


if __name__ == "__main__":
    # Test configuration
    config = HyperFleetJiraConfig()

    print("🔧 HyperFleet JIRA Configuration")
    print("=" * 40)

    # Validate configuration
    validation = config.validate_configuration()
    print("\n✅ Configuration Validation:")
    for item, status in validation.items():
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {item.replace('_', ' ').title()}")

    # Show sample queries
    print(f"\n📊 Sample Management Queries:")
    mgmt_queries = config.get_management_queries()
    for name, query in mgmt_queries.items():
        print(f"  • {name}: {query}")

    # Show setup instructions
    print(f"\n🔧 Setup Instructions:")
    print(setup_hyperfleet_jira_cli())

    print(f"\n🔍 Custom Field Discovery:")
    print(get_hyperfleet_custom_fields())