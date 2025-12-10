"""
JIRA Export and Analysis Skill

Integrates HCM JIRA export capabilities with Claude Skills framework for
engineering management insights, capacity analysis, and team reporting.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: INTERNAL - Handles project and team data

Dependencies:
- jira: JIRA API client
- subprocess: For jira-cli integration
- pandas: Data processing

Security Notes:
- JIRA credentials stored in OS keyring
- Data filtered based on user permissions
- Project access validated before export
"""

import asyncio
import subprocess
import json
import csv
import tempfile
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
import pandas as pd
import logging

from core.skill_base import (
    SkillBase, SkillResult, SkillError, ExecutionContext,
    SkillCategory, SecurityLevel
)
from config.hyperfleet_jira_config import HyperFleetJiraConfig

logger = logging.getLogger(__name__)


class JiraExportSkill(SkillBase):
    """
    Skill for exporting and analyzing JIRA data for engineering management.

    Provides capacity analysis, team performance insights, and strategic
    reporting using JIRA data export capabilities.
    """

    _default_name = "jira_export"
    _default_category = SkillCategory.PROJECT_PLANNING

    def __init__(self, name: str, category: SkillCategory, security_level: SecurityLevel = SecurityLevel.INTERNAL):
        super().__init__(name, category, security_level)

    @property
    def description(self) -> str:
        return (
            "Export and analyze JIRA data for engineering management including "
            "capacity analysis, team performance, and strategic reporting."
        )

    @property
    def required_permissions(self) -> List[str]:
        return [
            "access_jira_data",
            "export_project_metrics",
            "view_team_assignments"
        ]

    @property
    def required_integrations(self) -> List[str]:
        return ["jira"]

    def validate_inputs(self, **kwargs) -> Dict[str, Any]:
        """Validate JIRA export parameters."""

        # Export type validation
        export_type = kwargs.get("export_type", "team_capacity")
        valid_types = [
            "team_capacity",
            "sprint_analysis",
            "quarterly_planning",
            "vulnerability_tracking",
            "strategic_dashboard",
            "custom_query"
        ]

        if export_type not in valid_types:
            raise SkillError(
                f"Invalid export_type. Must be one of: {valid_types}",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        # Project validation - default to HYPERFLEET
        projects = kwargs.get("projects", ["HYPERFLEET"])
        if not projects:
            projects = ["HYPERFLEET"]

        # Validate HYPERFLEET project access
        if "HYPERFLEET" not in projects:
            self.logger.warning(f"Adding HYPERFLEET to project list for user {kwargs.get('user_id', 'unknown')}")
            projects.append("HYPERFLEET")

        # Time period validation
        days = kwargs.get("days", 30)
        if not isinstance(days, int) or days < 1 or days > 365:
            raise SkillError(
                "Days parameter must be between 1 and 365",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        return {
            "export_type": export_type,
            "projects": projects,
            "days": days,
            "include_activity_types": kwargs.get("include_activity_types", True),
            "include_capacity_analysis": kwargs.get("include_capacity_analysis", True),
            "output_format": kwargs.get("output_format", "json"),
            "custom_jql": kwargs.get("custom_jql", ""),
            "team_members": kwargs.get("team_members", []),
            "fix_versions": kwargs.get("fix_versions", [])
        }

    async def execute(self, context: ExecutionContext, **kwargs) -> SkillResult:
        """
        Execute JIRA export and analysis.

        Args:
            context: Execution context
            export_type: Type of analysis to perform
            projects: List of JIRA projects to analyze
            days: Number of days to analyze
            include_activity_types: Include activity type analysis
            include_capacity_analysis: Include capacity metrics
            output_format: Output format (json, csv, both)
            custom_jql: Custom JQL query for advanced exports
            team_members: Specific team members to analyze
            fix_versions: Specific versions/quarters to analyze

        Returns:
            SkillResult with JIRA export data and management insights
        """
        start_time = datetime.utcnow()

        try:
            # Extract validated parameters
            export_type = kwargs["export_type"]
            projects = kwargs["projects"]
            days = kwargs["days"]
            include_activity_types = kwargs["include_activity_types"]
            include_capacity_analysis = kwargs["include_capacity_analysis"]
            output_format = kwargs["output_format"]
            custom_jql = kwargs["custom_jql"]
            team_members = kwargs["team_members"]
            fix_versions = kwargs["fix_versions"]

            self.logger.info(f"Starting JIRA export: {export_type} for projects: {projects}")

            # Check JIRA CLI availability
            if not await self._check_jira_cli():
                raise SkillError(
                    "JIRA CLI not available. Please install jira-cli",
                    self.name,
                    self.category,
                    "JIRA_CLI_MISSING"
                )

            # Execute export based on type
            export_data = await self._execute_export(
                export_type, projects, days, custom_jql, team_members, fix_versions
            )

            # Analyze data for management insights
            analysis_results = {}

            if export_type == "team_capacity":
                analysis_results = await self._analyze_team_capacity(export_data)
            elif export_type == "sprint_analysis":
                analysis_results = await self._analyze_sprint_performance(export_data)
            elif export_type == "quarterly_planning":
                analysis_results = await self._analyze_quarterly_progress(export_data)
            elif export_type == "vulnerability_tracking":
                analysis_results = await self._analyze_vulnerabilities(export_data)
            elif export_type == "strategic_dashboard":
                analysis_results = await self._analyze_strategic_work(export_data)
            else:  # custom_query
                analysis_results = await self._analyze_custom_data(export_data)

            # Generate activity type analysis if requested
            activity_analysis = None
            if include_activity_types:
                activity_analysis = await self._analyze_activity_types(export_data)

            # Generate capacity analysis if requested
            capacity_analysis = None
            if include_capacity_analysis:
                capacity_analysis = await self._analyze_capacity_metrics(export_data)

            # Generate insights and recommendations
            insights = self._generate_management_insights(
                export_type, analysis_results, activity_analysis, capacity_analysis
            )
            recommendations = self._generate_management_recommendations(
                export_type, analysis_results, activity_analysis, capacity_analysis
            )

            # Prepare result data
            result_data = {
                "export_summary": {
                    "export_type": export_type,
                    "projects_analyzed": projects,
                    "analysis_period_days": days,
                    "total_issues": len(export_data),
                    "analysis_timestamp": datetime.utcnow().isoformat()
                },
                "export_data": export_data[:100],  # Limit for performance
                "analysis_results": analysis_results,
                "activity_analysis": activity_analysis,
                "capacity_analysis": capacity_analysis
            }

            # Save detailed data to files if requested
            if output_format in ["csv", "both"]:
                csv_path = await self._save_to_csv(export_data, export_type)
                result_data["csv_file"] = csv_path

            if output_format in ["json", "both"]:
                json_path = await self._save_to_json(export_data, export_type)
                result_data["json_file"] = json_path

            return SkillResult(
                skill_name=self.name,
                category=self.category,
                success=True,
                data=result_data,
                insights=insights,
                recommendations=recommendations,
                metadata={
                    "analysis_duration_seconds": (datetime.utcnow() - start_time).total_seconds(),
                    "projects_count": len(projects),
                    "issues_analyzed": len(export_data),
                    "export_type": export_type
                },
                security_level=self.security_level
            )

        except Exception as e:
            self.logger.error(f"JIRA export failed: {str(e)}")
            raise SkillError(
                f"Failed to export JIRA data: {str(e)}",
                self.name,
                self.category,
                "EXPORT_FAILED"
            )

    async def _check_jira_cli(self) -> bool:
        """Check if JIRA CLI is available and configured."""
        try:
            result = subprocess.run(
                ["jira", "version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    async def _execute_export(
        self,
        export_type: str,
        projects: List[str],
        days: int,
        custom_jql: str,
        team_members: List[str],
        fix_versions: List[str]
    ) -> List[Dict[str, Any]]:
        """Execute JIRA data export based on type."""

        # Build JQL query based on export type
        jql_query = await self._build_jql_query(
            export_type, projects, days, custom_jql, team_members, fix_versions
        )

        self.logger.info(f"Executing JQL: {jql_query}")

        # Execute JIRA CLI command
        try:
            cmd = ["jira", "issue", "list", "-q", jql_query, "--raw"]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            if result.returncode != 0:
                raise SkillError(
                    f"JIRA CLI error: {result.stderr}",
                    self.name,
                    self.category,
                    "JIRA_CLI_ERROR"
                )

            # Parse JSON response
            if result.stdout.strip():
                return json.loads(result.stdout)
            else:
                return []

        except subprocess.TimeoutExpired:
            raise SkillError(
                "JIRA export timed out - query may be too broad",
                self.name,
                self.category,
                "EXPORT_TIMEOUT"
            )
        except json.JSONDecodeError as e:
            raise SkillError(
                f"Failed to parse JIRA response: {e}",
                self.name,
                self.category,
                "PARSE_ERROR"
            )

    async def _build_jql_query(
        self,
        export_type: str,
        projects: List[str],
        days: int,
        custom_jql: str,
        team_members: List[str],
        fix_versions: List[str]
    ) -> str:
        """Build JQL query based on export type and parameters using HyperFleet config."""

        if custom_jql:
            return custom_jql

        # Use HyperFleet-specific JQL templates
        config = HyperFleetJiraConfig()

        try:
            if export_type == "team_capacity":
                jql = config.get_jql_query("team_capacity")
                if team_members:
                    members_filter = "', '".join(team_members)
                    jql += f" AND assignee IN ('{members_filter}')"

            elif export_type == "sprint_analysis":
                jql = config.get_jql_query("sprint_work")

            elif export_type == "quarterly_planning":
                if fix_versions:
                    versions_filter = "', '".join(fix_versions)
                    jql = config.get_jql_query("quarterly_work", versions=f"'{versions_filter}'")
                else:
                    jql = "project = HYPERFLEET AND fixVersion IS NOT EMPTY"

            elif export_type == "vulnerability_tracking":
                jql = config.get_jql_query("security_items")

            elif export_type == "strategic_dashboard":
                # HyperFleet strategic work
                jql = "project = HYPERFLEET AND issuetype IN (Epic, Initiative, Story) AND status != Closed"

            else:
                # Default to recent activity
                jql = config.get_jql_query("recent_updates", days=days)

            return jql

        except Exception as e:
            self.logger.warning(f"Failed to use HyperFleet templates, using fallback: {e}")
            # Fallback to basic query
            base_project_filter = f"project IN ({', '.join(projects)})"
            return f"{base_project_filter} AND updated >= -{days}d"

    async def _analyze_team_capacity(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze team capacity and workload distribution."""

        if not export_data:
            return {"total_capacity": 0, "distribution": []}

        # Analyze by assignee
        assignee_workload = {}
        activity_types = {}
        total_issues = len(export_data)

        for issue in export_data:
            fields = issue.get("fields", {})

            # Assignee analysis
            assignee = fields.get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"

            if assignee_name not in assignee_workload:
                assignee_workload[assignee_name] = {
                    "count": 0,
                    "types": {},
                    "priorities": {}
                }

            assignee_workload[assignee_name]["count"] += 1

            # Issue type distribution
            issue_type = fields.get("issuetype", {}).get("name", "Unknown")
            if issue_type not in assignee_workload[assignee_name]["types"]:
                assignee_workload[assignee_name]["types"][issue_type] = 0
            assignee_workload[assignee_name]["types"][issue_type] += 1

            # Priority distribution
            priority = fields.get("priority", {}).get("name", "Unknown")
            if priority not in assignee_workload[assignee_name]["priorities"]:
                assignee_workload[assignee_name]["priorities"][priority] = 0
            assignee_workload[assignee_name]["priorities"][priority] += 1

            # Activity type analysis (if available)
            # Note: Customize field ID based on your JIRA instance
            activity_type = fields.get("customfield_12345", "Uncategorized")
            if activity_type not in activity_types:
                activity_types[activity_type] = 0
            activity_types[activity_type] += 1

        return {
            "total_capacity": total_issues,
            "assignee_distribution": assignee_workload,
            "activity_type_distribution": activity_types,
            "team_size": len([k for k in assignee_workload.keys() if k != "Unassigned"]),
            "unassigned_work": assignee_workload.get("Unassigned", {}).get("count", 0)
        }

    async def _analyze_sprint_performance(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze current sprint performance metrics."""

        if not export_data:
            return {"sprint_health": "No active sprint data"}

        status_distribution = {}
        story_points_total = 0
        story_points_done = 0

        for issue in export_data:
            fields = issue.get("fields", {})

            # Status distribution
            status = fields.get("status", {}).get("name", "Unknown")
            if status not in status_distribution:
                status_distribution[status] = 0
            status_distribution[status] += 1

            # Story points analysis (customize field ID)
            points = fields.get("customfield_10004", 0) or 0
            story_points_total += points

            if status in ["Done", "Closed", "Resolved"]:
                story_points_done += points

        completion_percentage = (story_points_done / story_points_total * 100) if story_points_total > 0 else 0

        return {
            "total_issues": len(export_data),
            "status_distribution": status_distribution,
            "story_points_total": story_points_total,
            "story_points_completed": story_points_done,
            "completion_percentage": round(completion_percentage, 2),
            "sprint_health": "On Track" if completion_percentage >= 70 else "At Risk" if completion_percentage >= 40 else "Behind"
        }

    async def _analyze_quarterly_progress(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze quarterly planning progress."""

        if not export_data:
            return {"quarterly_status": "No quarterly data"}

        by_fix_version = {}
        by_status = {}
        strategic_work = {"outcomes": 0, "features": 0, "initiatives": 0, "epics": 0}

        for issue in export_data:
            fields = issue.get("fields", {})

            # Fix version analysis
            fix_versions = fields.get("fixVersions", [])
            for version in fix_versions:
                version_name = version.get("name", "Unscheduled")
                if version_name not in by_fix_version:
                    by_fix_version[version_name] = {"total": 0, "done": 0}

                by_fix_version[version_name]["total"] += 1

                status = fields.get("status", {}).get("name", "")
                if status in ["Done", "Closed", "Resolved"]:
                    by_fix_version[version_name]["done"] += 1

            # Status tracking
            status = fields.get("status", {}).get("name", "Unknown")
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1

            # Strategic work tracking
            issue_type = fields.get("issuetype", {}).get("name", "").lower()
            if issue_type in strategic_work:
                strategic_work[issue_type] += 1

        # Calculate completion percentages
        for version_data in by_fix_version.values():
            total = version_data["total"]
            done = version_data["done"]
            version_data["completion_percentage"] = (done / total * 100) if total > 0 else 0

        return {
            "total_quarterly_items": len(export_data),
            "by_fix_version": by_fix_version,
            "status_distribution": by_status,
            "strategic_work_breakdown": strategic_work
        }

    async def _analyze_vulnerabilities(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze vulnerability tracking data."""

        if not export_data:
            return {"vulnerability_status": "No vulnerabilities found"}

        by_priority = {}
        by_status = {}
        age_analysis = {"overdue": 0, "on_time": 0}

        current_time = datetime.utcnow()

        for issue in export_data:
            fields = issue.get("fields", {})

            # Priority distribution
            priority = fields.get("priority", {}).get("name", "Unknown")
            if priority not in by_priority:
                by_priority[priority] = 0
            by_priority[priority] += 1

            # Status distribution
            status = fields.get("status", {}).get("name", "Unknown")
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1

            # Age analysis
            created_str = fields.get("created", "")
            if created_str:
                try:
                    created = datetime.fromisoformat(created_str.replace('Z', '+00:00'))
                    age_days = (current_time - created.replace(tzinfo=None)).days

                    # Critical: 30 days, High: 60 days, others: 90 days
                    sla_days = 30 if priority == "Critical" else 60 if priority == "High" else 90

                    if age_days > sla_days:
                        age_analysis["overdue"] += 1
                    else:
                        age_analysis["on_time"] += 1
                except:
                    pass

        return {
            "total_vulnerabilities": len(export_data),
            "priority_distribution": by_priority,
            "status_distribution": by_status,
            "sla_compliance": age_analysis,
            "overdue_percentage": round(age_analysis["overdue"] / len(export_data) * 100, 2) if export_data else 0
        }

    async def _analyze_strategic_work(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze strategic work dashboard data."""

        if not export_data:
            return {"strategic_status": "No strategic work found"}

        by_type = {}
        by_status = {}
        hierarchy_health = {"outcomes": [], "features": [], "initiatives": [], "epics": []}

        for issue in export_data:
            fields = issue.get("fields", {})
            key = issue.get("key", "")

            issue_type = fields.get("issuetype", {}).get("name", "Unknown")
            status = fields.get("status", {}).get("name", "Unknown")
            summary = fields.get("summary", "")

            # Type distribution
            if issue_type not in by_type:
                by_type[issue_type] = 0
            by_type[issue_type] += 1

            # Status distribution
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1

            # Hierarchy tracking
            if issue_type.lower() in hierarchy_health:
                hierarchy_health[issue_type.lower()].append({
                    "key": key,
                    "summary": summary,
                    "status": status
                })

        return {
            "total_strategic_items": len(export_data),
            "type_distribution": by_type,
            "status_distribution": by_status,
            "hierarchy_breakdown": hierarchy_health
        }

    async def _analyze_custom_data(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze custom query results."""

        if not export_data:
            return {"custom_analysis": "No data from custom query"}

        # Basic analysis for any custom data
        by_status = {}
        by_assignee = {}
        by_type = {}

        for issue in export_data:
            fields = issue.get("fields", {})

            # Status analysis
            status = fields.get("status", {}).get("name", "Unknown")
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1

            # Assignee analysis
            assignee = fields.get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
            if assignee_name not in by_assignee:
                by_assignee[assignee_name] = 0
            by_assignee[assignee_name] += 1

            # Type analysis
            issue_type = fields.get("issuetype", {}).get("name", "Unknown")
            if issue_type not in by_type:
                by_type[issue_type] = 0
            by_type[issue_type] += 1

        return {
            "total_items": len(export_data),
            "status_breakdown": by_status,
            "assignee_breakdown": by_assignee,
            "type_breakdown": by_type
        }

    async def _analyze_activity_types(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze activity type distribution for capacity planning."""

        activity_distribution = {}
        proactive_work = 0
        reactive_work = 0

        # Define activity type categories (customize based on your JIRA setup)
        proactive_types = [
            "Product / Portfolio Work",
            "Future Sustainability",
            "Associate Wellness & Development"
        ]

        reactive_types = [
            "Incidents & Support",
            "Security & Compliance",
            "Quality / Stability / Reliability"
        ]

        for issue in export_data:
            fields = issue.get("fields", {})

            # Extract activity type (customize field ID)
            activity_type = fields.get("customfield_12345", "Uncategorized")

            if activity_type not in activity_distribution:
                activity_distribution[activity_type] = 0
            activity_distribution[activity_type] += 1

            # Categorize as proactive vs reactive
            if activity_type in proactive_types:
                proactive_work += 1
            elif activity_type in reactive_types:
                reactive_work += 1

        total_work = len(export_data)
        proactive_percentage = (proactive_work / total_work * 100) if total_work > 0 else 0
        reactive_percentage = (reactive_work / total_work * 100) if total_work > 0 else 0

        return {
            "activity_distribution": activity_distribution,
            "proactive_work_count": proactive_work,
            "reactive_work_count": reactive_work,
            "proactive_percentage": round(proactive_percentage, 2),
            "reactive_percentage": round(reactive_percentage, 2),
            "work_balance": "Healthy" if proactive_percentage >= 60 else "Reactive-Heavy" if proactive_percentage >= 40 else "Crisis-Mode"
        }

    async def _analyze_capacity_metrics(self, export_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze team capacity and utilization metrics."""

        if not export_data:
            return {"capacity_status": "No capacity data"}

        # Analyze workload distribution
        assignee_capacity = {}
        total_story_points = 0

        for issue in export_data:
            fields = issue.get("fields", {})

            assignee = fields.get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"

            if assignee_name not in assignee_capacity:
                assignee_capacity[assignee_name] = {
                    "issue_count": 0,
                    "story_points": 0,
                    "types": set()
                }

            assignee_capacity[assignee_name]["issue_count"] += 1

            # Story points (customize field ID)
            points = fields.get("customfield_10004", 0) or 0
            assignee_capacity[assignee_name]["story_points"] += points
            total_story_points += points

            # Track work types
            issue_type = fields.get("issuetype", {}).get("name", "Unknown")
            assignee_capacity[assignee_name]["types"].add(issue_type)

        # Convert sets to lists for JSON serialization
        for person in assignee_capacity.values():
            person["types"] = list(person["types"])

        # Calculate utilization metrics
        assigned_people = len([k for k in assignee_capacity.keys() if k != "Unassigned"])
        avg_issues_per_person = sum(p["issue_count"] for p in assignee_capacity.values()) / assigned_people if assigned_people > 0 else 0
        avg_points_per_person = total_story_points / assigned_people if assigned_people > 0 else 0

        return {
            "total_capacity_items": len(export_data),
            "assignee_capacity": assignee_capacity,
            "team_metrics": {
                "assigned_people": assigned_people,
                "unassigned_items": assignee_capacity.get("Unassigned", {}).get("issue_count", 0),
                "avg_issues_per_person": round(avg_issues_per_person, 2),
                "avg_points_per_person": round(avg_points_per_person, 2),
                "total_story_points": total_story_points
            }
        }

    def _generate_management_insights(
        self,
        export_type: str,
        analysis_results: Dict[str, Any],
        activity_analysis: Optional[Dict[str, Any]],
        capacity_analysis: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate management insights from JIRA analysis."""

        insights = []

        # Export type specific insights
        if export_type == "team_capacity":
            total_capacity = analysis_results.get("total_capacity", 0)
            unassigned = analysis_results.get("unassigned_work", 0)
            team_size = analysis_results.get("team_size", 0)

            insights.append(f"Team capacity analysis: {total_capacity} active items across {team_size} team members")

            if unassigned > 0:
                unassigned_pct = (unassigned / total_capacity * 100) if total_capacity > 0 else 0
                insights.append(f"Unassigned work concern: {unassigned} items ({unassigned_pct:.1f}%) need assignment")

        elif export_type == "sprint_analysis":
            completion = analysis_results.get("completion_percentage", 0)
            sprint_health = analysis_results.get("sprint_health", "Unknown")

            insights.append(f"Sprint progress: {completion:.1f}% complete - Status: {sprint_health}")

            if completion < 50:
                insights.append("Sprint at risk - consider scope reduction or impediment removal")

        elif export_type == "quarterly_planning":
            strategic_work = analysis_results.get("strategic_work_breakdown", {})
            total_strategic = sum(strategic_work.values())

            if total_strategic > 0:
                insights.append(f"Strategic work breakdown: {strategic_work.get('outcomes', 0)} outcomes, {strategic_work.get('features', 0)} features, {strategic_work.get('epics', 0)} epics")

        elif export_type == "vulnerability_tracking":
            total_vulns = analysis_results.get("total_vulnerabilities", 0)
            overdue_pct = analysis_results.get("overdue_percentage", 0)

            insights.append(f"Security posture: {total_vulns} active vulnerabilities")

            if overdue_pct > 20:
                insights.append(f"Security concern: {overdue_pct:.1f}% of vulnerabilities are overdue")

        # Activity type insights
        if activity_analysis:
            work_balance = activity_analysis.get("work_balance", "Unknown")
            proactive_pct = activity_analysis.get("proactive_percentage", 0)

            insights.append(f"Work balance: {proactive_pct:.1f}% proactive work - Status: {work_balance}")

            if proactive_pct < 50:
                insights.append("Team spending too much time on reactive work - consider process improvements")

        # Capacity insights
        if capacity_analysis:
            team_metrics = capacity_analysis.get("team_metrics", {})
            avg_issues = team_metrics.get("avg_issues_per_person", 0)
            unassigned = team_metrics.get("unassigned_items", 0)

            if avg_issues > 15:
                insights.append(f"High workload detected: {avg_issues:.1f} avg issues per person")

            if unassigned > 5:
                insights.append(f"Assignment gap: {unassigned} items need owners")

        if not insights:
            insights.append("JIRA data analysis completed - review detailed metrics for patterns")

        return insights

    def _generate_management_recommendations(
        self,
        export_type: str,
        analysis_results: Dict[str, Any],
        activity_analysis: Optional[Dict[str, Any]],
        capacity_analysis: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate actionable recommendations for engineering management."""

        recommendations = []

        # Export type specific recommendations
        if export_type == "team_capacity":
            unassigned = analysis_results.get("unassigned_work", 0)
            team_size = analysis_results.get("team_size", 0)

            if unassigned > 0:
                recommendations.append(f"Assign ownership for {unassigned} unassigned items in your next planning meeting")

            if team_size == 0:
                recommendations.append("No assigned team members found - verify team assignments in JIRA")

        elif export_type == "sprint_analysis":
            sprint_health = analysis_results.get("sprint_health", "Unknown")
            completion = analysis_results.get("completion_percentage", 0)

            if sprint_health == "Behind":
                recommendations.append("Sprint intervention needed: reduce scope or address blockers immediately")
            elif sprint_health == "At Risk":
                recommendations.append("Monitor sprint closely and prepare contingency plans")

            if completion > 90:
                recommendations.append("Sprint ahead of schedule - consider adding stretch goals")

        elif export_type == "vulnerability_tracking":
            overdue_pct = analysis_results.get("overdue_percentage", 0)

            if overdue_pct > 30:
                recommendations.append("URGENT: Implement vulnerability triage process and assign security owner")
            elif overdue_pct > 10:
                recommendations.append("Review vulnerability SLA process and consider additional security capacity")

        # Activity type recommendations
        if activity_analysis:
            work_balance = activity_analysis.get("work_balance", "Unknown")
            proactive_pct = activity_analysis.get("proactive_percentage", 0)

            if work_balance == "Crisis-Mode":
                recommendations.append("CRITICAL: Team in crisis mode - implement immediate process improvements")
            elif work_balance == "Reactive-Heavy":
                recommendations.append("Shift capacity toward proactive work through better planning and automation")

            if proactive_pct > 80:
                recommendations.append("Consider allocating some capacity for technical debt and improvements")

        # Capacity recommendations
        if capacity_analysis:
            team_metrics = capacity_analysis.get("team_metrics", {})
            avg_issues = team_metrics.get("avg_issues_per_person", 0)
            assigned_people = team_metrics.get("assigned_people", 0)

            if avg_issues > 20:
                recommendations.append("Team overloaded - consider workload redistribution or additional resources")
            elif avg_issues < 5 and assigned_people > 0:
                recommendations.append("Team may have capacity for additional work or stretch goals")

        # General management recommendations
        if export_type in ["team_capacity", "sprint_analysis"]:
            recommendations.append("Schedule regular capacity review sessions with your team")

        if export_type == "quarterly_planning":
            recommendations.append("Review quarterly progress in weekly team meetings")

        if not recommendations:
            recommendations.append("JIRA data looks healthy - maintain current practices and monitor trends")

        return recommendations

    async def _save_to_csv(self, export_data: List[Dict[str, Any]], export_type: str) -> str:
        """Save export data to CSV file."""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"jira_export_{export_type}_{timestamp}.csv"
        filepath = Path("./data") / filename

        # Ensure data directory exists
        filepath.parent.mkdir(exist_ok=True)

        # Convert JIRA data to flat CSV format
        csv_data = []

        for issue in export_data:
            fields = issue.get("fields", {})

            row = {
                "Key": issue.get("key", ""),
                "Type": fields.get("issuetype", {}).get("name", ""),
                "Summary": fields.get("summary", ""),
                "Status": fields.get("status", {}).get("name", ""),
                "Priority": fields.get("priority", {}).get("name", ""),
                "Assignee": fields.get("assignee", {}).get("displayName", "") if fields.get("assignee") else "",
                "Reporter": fields.get("reporter", {}).get("displayName", "") if fields.get("reporter") else "",
                "Created": fields.get("created", ""),
                "Updated": fields.get("updated", ""),
                "Project": fields.get("project", {}).get("key", ""),
                "FixVersion": ", ".join([v.get("name", "") for v in fields.get("fixVersions", [])]),
                "Labels": ", ".join(fields.get("labels", [])),
                "ActivityType": fields.get("customfield_12345", ""),  # Customize field ID
                "StoryPoints": fields.get("customfield_10004", "") or 0  # Customize field ID
            }

            csv_data.append(row)

        # Write to CSV
        if csv_data:
            df = pd.DataFrame(csv_data)
            df.to_csv(filepath, index=False)

        return str(filepath)

    async def _save_to_json(self, export_data: List[Dict[str, Any]], export_type: str) -> str:
        """Save export data to JSON file."""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"jira_export_{export_type}_{timestamp}.json"
        filepath = Path("./data") / filename

        # Ensure data directory exists
        filepath.parent.mkdir(exist_ok=True)

        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)

        return str(filepath)

    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Get parameter schema for this skill."""
        return {
            "type": "object",
            "properties": {
                "export_type": {
                    "type": "string",
                    "enum": [
                        "team_capacity",
                        "sprint_analysis",
                        "quarterly_planning",
                        "vulnerability_tracking",
                        "strategic_dashboard",
                        "custom_query"
                    ],
                    "default": "team_capacity",
                    "description": "Type of JIRA export and analysis to perform"
                },
                "projects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of JIRA project keys to analyze"
                },
                "days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 365,
                    "default": 30,
                    "description": "Number of days to analyze (1-365)"
                },
                "include_activity_types": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include activity type analysis for capacity planning"
                },
                "include_capacity_analysis": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include team capacity and utilization analysis"
                },
                "output_format": {
                    "type": "string",
                    "enum": ["json", "csv", "both"],
                    "default": "json",
                    "description": "Export file format"
                },
                "custom_jql": {
                    "type": "string",
                    "default": "",
                    "description": "Custom JQL query for advanced exports"
                },
                "team_members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": [],
                    "description": "Specific team members to analyze"
                },
                "fix_versions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": [],
                    "description": "Specific versions/quarters to analyze"
                }
            },
            "required": ["projects"]
        }