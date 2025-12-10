"""
Team Performance Analytics Skill

Analyzes team productivity, velocity, and health metrics from multiple data sources
including Git commits, PR reviews, and project management tools.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: CONFIDENTIAL - Handles individual performance data

Dependencies:
- GitPython: Git repository analysis
- pandas: Data processing
- plotly: Visualization generation

Security Notes:
- Individual performance data is aggregated for privacy
- Raw commit data includes user attribution for managers only
- Burnout indicators use anonymized patterns
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from git import Repo
import json
import logging

from core.skill_base import (
    SkillBase, SkillResult, SkillError, ExecutionContext,
    SkillCategory, SecurityLevel
)

logger = logging.getLogger(__name__)


class TeamPerformanceAnalytics(SkillBase):
    """
    Skill for analyzing team performance metrics and health indicators.

    Provides comprehensive analysis of team productivity, velocity trends,
    collaboration patterns, and early warning indicators for potential issues.
    """

    _default_name = "team_performance"
    _default_category = SkillCategory.TEAM_PERFORMANCE

    def __init__(self, name: str, category: SkillCategory, security_level: SecurityLevel = SecurityLevel.CONFIDENTIAL):
        super().__init__(name, category, security_level)

    @property
    def description(self) -> str:
        return (
            "Analyzes team performance metrics including velocity, productivity trends, "
            "collaboration patterns, and team health indicators from Git and project data."
        )

    @property
    def required_permissions(self) -> List[str]:
        return [
            "read_team_metrics",
            "access_git_repositories",
            "view_team_performance"
        ]

    @property
    def required_integrations(self) -> List[str]:
        return ["git"]  # Jira optional for enhanced metrics

    def validate_inputs(self, **kwargs) -> Dict[str, Any]:
        """Validate team performance analysis parameters."""

        # Required parameters
        team_ids = kwargs.get("team_ids", [])
        if not team_ids:
            raise SkillError(
                "At least one team_id must be specified",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        # Time period validation
        days = kwargs.get("days", 30)
        if not isinstance(days, int) or days < 1 or days > 365:
            raise SkillError(
                "Days parameter must be between 1 and 365",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        # Repository paths validation
        repo_paths = kwargs.get("repo_paths", [])
        if not repo_paths:
            raise SkillError(
                "At least one repository path must be specified",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        return {
            "team_ids": team_ids,
            "repo_paths": repo_paths,
            "days": days,
            "include_individual_metrics": kwargs.get("include_individual_metrics", False),
            "include_burnout_analysis": kwargs.get("include_burnout_analysis", True),
            "generate_visualizations": kwargs.get("generate_visualizations", True)
        }

    async def execute(self, context: ExecutionContext, **kwargs) -> SkillResult:
        """
        Execute team performance analysis.

        Args:
            context: Execution context
            team_ids: List of team identifiers to analyze
            repo_paths: List of Git repository paths
            days: Number of days to analyze (default: 30)
            include_individual_metrics: Include individual contributor metrics
            include_burnout_analysis: Include burnout risk analysis
            generate_visualizations: Generate performance charts

        Returns:
            SkillResult with team performance insights and recommendations
        """
        start_time = datetime.utcnow()

        try:
            # Extract validated parameters
            team_ids = kwargs["team_ids"]
            repo_paths = kwargs["repo_paths"]
            days = kwargs["days"]
            include_individual = kwargs["include_individual_metrics"]
            include_burnout = kwargs["include_burnout_analysis"]
            generate_viz = kwargs["generate_visualizations"]

            # Security check: Individual metrics require elevated permissions
            if include_individual and "view_individual_performance" not in context.permissions:
                self.logger.warning(
                    f"User {context.user_id} requested individual metrics without permission"
                )
                include_individual = False

            self.logger.info(f"Starting team performance analysis for teams: {team_ids}")

            # Analyze Git repositories
            git_metrics = await self._analyze_git_repositories(repo_paths, days, team_ids)

            # Analyze team velocity and productivity
            velocity_metrics = await self._analyze_velocity_trends(git_metrics, days)

            # Analyze collaboration patterns
            collaboration_metrics = await self._analyze_collaboration(git_metrics)

            # Analyze team health indicators
            health_metrics = await self._analyze_team_health(git_metrics, include_burnout)

            # Generate individual metrics if permitted and requested
            individual_metrics = None
            if include_individual:
                individual_metrics = await self._analyze_individual_performance(git_metrics)

            # Generate insights and recommendations
            insights = self._generate_insights(
                velocity_metrics, collaboration_metrics, health_metrics
            )
            recommendations = self._generate_recommendations(
                velocity_metrics, collaboration_metrics, health_metrics
            )

            # Generate visualizations if requested
            visualizations = None
            if generate_viz:
                visualizations = await self._generate_visualizations(
                    velocity_metrics, collaboration_metrics, health_metrics
                )

            # Prepare result data
            result_data = {
                "team_summary": {
                    "teams_analyzed": team_ids,
                    "repositories_analyzed": len(repo_paths),
                    "analysis_period_days": days,
                    "total_commits": git_metrics.get("total_commits", 0),
                    "total_contributors": git_metrics.get("unique_contributors", 0)
                },
                "velocity_metrics": velocity_metrics,
                "collaboration_metrics": collaboration_metrics,
                "health_metrics": health_metrics,
                "visualizations": visualizations
            }

            # Add individual metrics if included
            if individual_metrics:
                result_data["individual_metrics"] = individual_metrics

            return SkillResult(
                skill_name=self.name,
                category=self.category,
                success=True,
                data=result_data,
                insights=insights,
                recommendations=recommendations,
                metadata={
                    "analysis_duration_seconds": (datetime.utcnow() - start_time).total_seconds(),
                    "teams_count": len(team_ids),
                    "repositories_count": len(repo_paths),
                    "individual_metrics_included": include_individual
                },
                security_level=self.security_level
            )

        except Exception as e:
            self.logger.error(f"Team performance analysis failed: {str(e)}")
            raise SkillError(
                f"Failed to analyze team performance: {str(e)}",
                self.name,
                self.category,
                "ANALYSIS_FAILED"
            )

    async def _analyze_git_repositories(
        self,
        repo_paths: List[str],
        days: int,
        team_ids: List[str]
    ) -> Dict[str, Any]:
        """Analyze Git repositories for team activity metrics."""

        since_date = datetime.utcnow() - timedelta(days=days)
        all_commits = []

        for repo_path in repo_paths:
            try:
                repo = Repo(repo_path)

                # Get commits from the specified period
                commits = list(repo.iter_commits(since=since_date))

                for commit in commits:
                    commit_data = {
                        "repository": repo_path,
                        "hash": commit.hexsha[:8],
                        "author": commit.author.name,
                        "author_email": commit.author.email,
                        "message": commit.message.strip(),
                        "date": commit.authored_datetime,
                        "files_changed": len(commit.stats.files),
                        "insertions": commit.stats.total["insertions"],
                        "deletions": commit.stats.total["deletions"],
                        "lines_changed": commit.stats.total["lines"]
                    }
                    all_commits.append(commit_data)

                self.logger.debug(f"Analyzed {len(commits)} commits from {repo_path}")

            except Exception as e:
                self.logger.warning(f"Failed to analyze repository {repo_path}: {e}")
                continue

        # Convert to DataFrame for analysis
        df = pd.DataFrame(all_commits)

        if df.empty:
            return {
                "total_commits": 0,
                "unique_contributors": 0,
                "commits_data": [],
                "daily_activity": {}
            }

        # Calculate metrics
        total_commits = len(df)
        unique_contributors = df["author"].nunique()

        # Daily activity breakdown
        df["date_only"] = df["date"].dt.date
        daily_activity = df.groupby("date_only").size().to_dict()

        # Convert dates to strings for JSON serialization
        daily_activity_str = {
            str(date): count for date, count in daily_activity.items()
        }

        return {
            "total_commits": total_commits,
            "unique_contributors": unique_contributors,
            "commits_data": df.to_dict("records"),
            "daily_activity": daily_activity_str,
            "average_files_per_commit": df["files_changed"].mean(),
            "average_lines_per_commit": df["lines_changed"].mean()
        }

    async def _analyze_velocity_trends(self, git_metrics: Dict[str, Any], days: int) -> Dict[str, Any]:
        """Analyze team velocity and productivity trends."""

        commits_data = git_metrics.get("commits_data", [])
        if not commits_data:
            return {"velocity_trend": "insufficient_data"}

        df = pd.DataFrame(commits_data)
        df["date"] = pd.to_datetime(df["date"])

        # Calculate weekly velocity
        df["week"] = df["date"].dt.to_period("W")
        weekly_commits = df.groupby("week").size()
        weekly_lines = df.groupby("week")["lines_changed"].sum()

        # Calculate trend
        if len(weekly_commits) >= 2:
            recent_avg = weekly_commits.tail(2).mean()
            older_avg = weekly_commits.head(2).mean() if len(weekly_commits) > 2 else recent_avg

            velocity_change = (recent_avg - older_avg) / older_avg * 100 if older_avg > 0 else 0
        else:
            velocity_change = 0

        # Determine trend direction
        if velocity_change > 10:
            trend = "increasing"
        elif velocity_change < -10:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "velocity_trend": trend,
            "velocity_change_percent": round(velocity_change, 2),
            "weekly_commit_average": round(weekly_commits.mean(), 2),
            "weekly_lines_average": round(weekly_lines.mean(), 2),
            "current_week_commits": weekly_commits.iloc[-1] if not weekly_commits.empty else 0,
            "weekly_data": {
                str(week): count for week, count in weekly_commits.items()
            }
        }

    async def _analyze_collaboration(self, git_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze team collaboration patterns."""

        commits_data = git_metrics.get("commits_data", [])
        if not commits_data:
            return {"collaboration_score": 0}

        df = pd.DataFrame(commits_data)

        # Analyze commit distribution among team members
        author_commits = df["author"].value_counts()

        # Calculate collaboration metrics
        unique_authors = len(author_commits)
        max_commits = author_commits.max()
        min_commits = author_commits.min()

        # Distribution fairness (lower is better distributed)
        distribution_ratio = max_commits / min_commits if min_commits > 0 else float("inf")

        # Collaboration score (1-10, higher is better)
        if unique_authors == 1:
            collaboration_score = 1  # Single contributor
        elif distribution_ratio <= 2:
            collaboration_score = 9  # Very balanced
        elif distribution_ratio <= 3:
            collaboration_score = 7  # Well balanced
        elif distribution_ratio <= 5:
            collaboration_score = 5  # Moderately balanced
        else:
            collaboration_score = 3  # Unbalanced

        # Analyze commit message quality (simple heuristic)
        avg_message_length = df["message"].str.len().mean()
        quality_score = min(10, max(1, avg_message_length / 10))  # 1-10 scale

        return {
            "collaboration_score": collaboration_score,
            "unique_contributors": unique_authors,
            "contribution_distribution": author_commits.to_dict(),
            "distribution_ratio": round(distribution_ratio, 2) if distribution_ratio != float("inf") else "N/A",
            "commit_message_quality_score": round(quality_score, 2),
            "average_message_length": round(avg_message_length, 2)
        }

    async def _analyze_team_health(self, git_metrics: Dict[str, Any], include_burnout: bool) -> Dict[str, Any]:
        """Analyze team health indicators including burnout risk."""

        commits_data = git_metrics.get("commits_data", [])
        if not commits_data:
            return {"health_status": "insufficient_data"}

        df = pd.DataFrame(commits_data)
        df["date"] = pd.to_datetime(df["date"])
        df["hour"] = df["date"].dt.hour
        df["weekday"] = df["date"].dt.weekday  # 0 = Monday

        # Analyze working patterns
        weekend_commits = df[df["weekday"].isin([5, 6])].shape[0]  # Saturday, Sunday
        total_commits = len(df)
        weekend_ratio = weekend_commits / total_commits if total_commits > 0 else 0

        # Analyze late-night commits (potential burnout indicator)
        late_night_commits = df[(df["hour"] >= 22) | (df["hour"] <= 6)].shape[0]
        late_night_ratio = late_night_commits / total_commits if total_commits > 0 else 0

        # Calculate health score (1-10, higher is better)
        health_score = 10

        # Penalize excessive weekend work
        if weekend_ratio > 0.3:
            health_score -= 3
        elif weekend_ratio > 0.2:
            health_score -= 2
        elif weekend_ratio > 0.1:
            health_score -= 1

        # Penalize excessive late-night work
        if late_night_ratio > 0.2:
            health_score -= 3
        elif late_night_ratio > 0.1:
            health_score -= 2
        elif late_night_ratio > 0.05:
            health_score -= 1

        # Determine health status
        if health_score >= 8:
            health_status = "excellent"
        elif health_score >= 6:
            health_status = "good"
        elif health_score >= 4:
            health_status = "concerning"
        else:
            health_status = "poor"

        result = {
            "health_status": health_status,
            "health_score": max(1, health_score),
            "weekend_work_ratio": round(weekend_ratio, 3),
            "late_night_work_ratio": round(late_night_ratio, 3),
            "working_pattern_analysis": {
                "weekend_commits": weekend_commits,
                "late_night_commits": late_night_commits,
                "total_commits": total_commits
            }
        }

        # Add burnout analysis if requested
        if include_burnout:
            burnout_indicators = await self._analyze_burnout_risk(df)
            result["burnout_analysis"] = burnout_indicators

        return result

    async def _analyze_burnout_risk(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze burnout risk indicators from commit patterns."""

        # Daily commit intensity
        df["date_only"] = df["date"].dt.date
        daily_commits = df.groupby("date_only").size()

        # Calculate burnout risk factors
        risk_factors = []
        risk_score = 0

        # Factor 1: Excessive daily commits
        high_intensity_days = (daily_commits > daily_commits.quantile(0.9)).sum()
        if high_intensity_days > len(daily_commits) * 0.2:
            risk_factors.append("frequent_high_intensity_days")
            risk_score += 2

        # Factor 2: Irregular working patterns
        work_consistency = daily_commits.std() / daily_commits.mean() if daily_commits.mean() > 0 else 0
        if work_consistency > 2:
            risk_factors.append("irregular_work_patterns")
            risk_score += 1

        # Factor 3: Sustained high activity without breaks
        consecutive_high_days = 0
        max_consecutive = 0
        for commits in daily_commits:
            if commits > daily_commits.mean() * 1.5:
                consecutive_high_days += 1
                max_consecutive = max(max_consecutive, consecutive_high_days)
            else:
                consecutive_high_days = 0

        if max_consecutive > 5:
            risk_factors.append("sustained_high_activity")
            risk_score += 3

        # Determine risk level
        if risk_score >= 5:
            risk_level = "high"
        elif risk_score >= 3:
            risk_level = "medium"
        elif risk_score >= 1:
            risk_level = "low"
        else:
            risk_level = "minimal"

        return {
            "risk_level": risk_level,
            "risk_score": risk_score,
            "risk_factors": risk_factors,
            "max_consecutive_high_intensity_days": max_consecutive,
            "work_consistency_score": round(work_consistency, 2)
        }

    async def _analyze_individual_performance(self, git_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze individual contributor performance (requires elevated permissions)."""

        commits_data = git_metrics.get("commits_data", [])
        if not commits_data:
            return {}

        df = pd.DataFrame(commits_data)

        # Group by author for individual metrics
        individual_stats = df.groupby("author").agg({
            "hash": "count",  # commit count
            "lines_changed": ["mean", "sum"],
            "files_changed": "mean"
        }).round(2)

        # Flatten column names
        individual_stats.columns = [
            "commit_count", "avg_lines_per_commit", "total_lines",
            "avg_files_per_commit"
        ]

        # Convert to dictionary for each person
        individual_metrics = {}
        for author, stats in individual_stats.iterrows():
            individual_metrics[author] = {
                "commits": int(stats["commit_count"]),
                "total_lines_changed": int(stats["total_lines"]),
                "avg_lines_per_commit": float(stats["avg_lines_per_commit"]),
                "avg_files_per_commit": float(stats["avg_files_per_commit"])
            }

        return individual_metrics

    async def _generate_visualizations(
        self,
        velocity_metrics: Dict[str, Any],
        collaboration_metrics: Dict[str, Any],
        health_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate performance visualization charts."""

        visualizations = {}

        try:
            # Velocity trend chart
            weekly_data = velocity_metrics.get("weekly_data", {})
            if weekly_data:
                weeks = list(weekly_data.keys())
                commits = list(weekly_data.values())

                fig = go.Figure(data=go.Scatter(x=weeks, y=commits, mode='lines+markers'))
                fig.update_layout(
                    title="Team Velocity Trend (Weekly Commits)",
                    xaxis_title="Week",
                    yaxis_title="Commits"
                )
                visualizations["velocity_trend"] = fig.to_html(include_plotlyjs="cdn")

            # Collaboration distribution chart
            contribution_data = collaboration_metrics.get("contribution_distribution", {})
            if contribution_data:
                authors = list(contribution_data.keys())
                commits = list(contribution_data.values())

                fig = go.Figure(data=go.Bar(x=authors, y=commits))
                fig.update_layout(
                    title="Commit Distribution by Contributor",
                    xaxis_title="Contributor",
                    yaxis_title="Commits"
                )
                visualizations["contribution_distribution"] = fig.to_html(include_plotlyjs="cdn")

        except Exception as e:
            self.logger.warning(f"Failed to generate some visualizations: {e}")

        return visualizations

    def _generate_insights(
        self,
        velocity_metrics: Dict[str, Any],
        collaboration_metrics: Dict[str, Any],
        health_metrics: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable insights from team performance analysis."""

        insights = []

        # Velocity insights
        velocity_trend = velocity_metrics.get("velocity_trend", "stable")
        velocity_change = velocity_metrics.get("velocity_change_percent", 0)

        if velocity_trend == "increasing":
            insights.append(f"Team velocity is increasing by {velocity_change:.1f}% - momentum is building")
        elif velocity_trend == "decreasing":
            insights.append(f"Team velocity is decreasing by {abs(velocity_change):.1f}% - investigate potential blockers")
        else:
            insights.append("Team velocity is stable - consistent delivery pace maintained")

        # Collaboration insights
        collaboration_score = collaboration_metrics.get("collaboration_score", 0)
        unique_contributors = collaboration_metrics.get("unique_contributors", 0)

        if collaboration_score >= 7:
            insights.append(f"Strong collaboration with {unique_contributors} active contributors and balanced work distribution")
        elif collaboration_score >= 5:
            insights.append("Moderate collaboration - consider improving work distribution among team members")
        else:
            insights.append("Low collaboration detected - work may be concentrated among few contributors")

        # Health insights
        health_status = health_metrics.get("health_status", "unknown")
        weekend_ratio = health_metrics.get("weekend_work_ratio", 0)
        late_night_ratio = health_metrics.get("late_night_work_ratio", 0)

        if health_status == "excellent":
            insights.append("Team maintains excellent work-life balance with healthy working patterns")
        elif health_status in ["concerning", "poor"]:
            if weekend_ratio > 0.2:
                insights.append(f"High weekend work activity ({weekend_ratio:.1%}) suggests potential workload issues")
            if late_night_ratio > 0.1:
                insights.append(f"Significant late-night commits ({late_night_ratio:.1%}) may indicate deadline pressure")

        # Burnout analysis insights
        burnout_analysis = health_metrics.get("burnout_analysis", {})
        if burnout_analysis:
            risk_level = burnout_analysis.get("risk_level", "minimal")
            if risk_level in ["medium", "high"]:
                risk_factors = burnout_analysis.get("risk_factors", [])
                insights.append(f"Burnout risk level: {risk_level}. Key factors: {', '.join(risk_factors)}")

        return insights

    def _generate_recommendations(
        self,
        velocity_metrics: Dict[str, Any],
        collaboration_metrics: Dict[str, Any],
        health_metrics: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable recommendations based on analysis."""

        recommendations = []

        # Velocity recommendations
        velocity_trend = velocity_metrics.get("velocity_trend", "stable")
        if velocity_trend == "decreasing":
            recommendations.append("Investigate velocity decline: check for new team members, process changes, or technical debt")
            recommendations.append("Consider sprint retrospectives to identify and address delivery obstacles")

        # Collaboration recommendations
        collaboration_score = collaboration_metrics.get("collaboration_score", 0)
        distribution_ratio = collaboration_metrics.get("distribution_ratio", 1)

        if collaboration_score < 5:
            recommendations.append("Improve work distribution through pair programming and knowledge sharing sessions")

        if isinstance(distribution_ratio, (int, float)) and distribution_ratio > 3:
            recommendations.append("Work is concentrated among few contributors - implement rotation and mentoring")

        # Health recommendations
        health_status = health_metrics.get("health_status", "unknown")
        weekend_ratio = health_metrics.get("weekend_work_ratio", 0)
        late_night_ratio = health_metrics.get("late_night_work_ratio", 0)

        if weekend_ratio > 0.15:
            recommendations.append("Reduce weekend work through better sprint planning and workload management")

        if late_night_ratio > 0.1:
            recommendations.append("Address late-night work patterns through deadline adjustments and capacity planning")

        # Burnout recommendations
        burnout_analysis = health_metrics.get("burnout_analysis", {})
        if burnout_analysis:
            risk_level = burnout_analysis.get("risk_level", "minimal")
            if risk_level == "high":
                recommendations.append("URGENT: Implement immediate workload reduction and mandatory time off")
            elif risk_level == "medium":
                recommendations.append("Monitor team workload closely and consider temporary capacity adjustments")

        # General recommendations
        if not recommendations:
            recommendations.append("Team performance is healthy - maintain current practices and monitor trends")

        return recommendations

    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Get parameter schema for this skill."""
        return {
            "type": "object",
            "properties": {
                "team_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of team identifiers to analyze"
                },
                "repo_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Git repository paths to analyze"
                },
                "days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 365,
                    "default": 30,
                    "description": "Number of days to analyze (1-365)"
                },
                "include_individual_metrics": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include individual contributor metrics (requires elevated permissions)"
                },
                "include_burnout_analysis": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include burnout risk analysis"
                },
                "generate_visualizations": {
                    "type": "boolean",
                    "default": True,
                    "description": "Generate performance charts and visualizations"
                }
            },
            "required": ["team_ids", "repo_paths"]
        }