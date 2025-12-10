"""
Test suite for Team Performance Analytics Skill

Tests cover functionality, edge cases, security, and performance
requirements for the team performance analysis skill.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Tests handle sensitive performance data

Security Notes:
- Test data is synthetic and anonymized
- No real team member data in tests
- All test credentials are mocked
"""

import pytest
import asyncio
import tempfile
import os
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pandas as pd

from core.skill_base import SkillError, ExecutionContext, SecurityLevel
from skills.team_performance import TeamPerformanceAnalytics


class TestTeamPerformanceAnalytics:
    """Test suite for Team Performance Analytics skill."""

    def setup_method(self):
        """Set up test environment before each test."""
        self.skill = TeamPerformanceAnalytics(
            name="test_team_performance",
            category=self.skill.SkillCategory.TEAM_PERFORMANCE,
            security_level=SecurityLevel.CONFIDENTIAL
        )

        self.valid_context = ExecutionContext(
            user_id="test_manager",
            user_role="senior_manager",
            team_ids=["team1", "team2"],
            organization_id="test_org",
            permissions=[
                "read_team_metrics",
                "access_git_repositories",
                "view_team_performance"
            ],
            request_id="test_request_001"
        )

    def test_skill_properties(self):
        """Test basic skill properties and metadata."""
        assert self.skill.name == "test_team_performance"
        assert self.skill.category == self.skill.SkillCategory.TEAM_PERFORMANCE
        assert self.skill.security_level == SecurityLevel.CONFIDENTIAL
        assert "team productivity" in self.skill.description.lower()

        # Required permissions
        required_perms = self.skill.required_permissions
        assert "read_team_metrics" in required_perms
        assert "access_git_repositories" in required_perms
        assert "view_team_performance" in required_perms

        # Required integrations
        assert "git" in self.skill.required_integrations

    def test_validate_inputs_success(self):
        """Test successful input validation."""
        valid_inputs = {
            "team_ids": ["team1", "team2"],
            "repo_paths": ["/repo1", "/repo2"],
            "days": 30,
            "include_individual_metrics": False,
            "include_burnout_analysis": True,
            "generate_visualizations": True
        }

        result = self.skill.validate_inputs(**valid_inputs)

        assert result["team_ids"] == ["team1", "team2"]
        assert result["repo_paths"] == ["/repo1", "/repo2"]
        assert result["days"] == 30
        assert result["include_individual_metrics"] is False
        assert result["include_burnout_analysis"] is True
        assert result["generate_visualizations"] is True

    def test_validate_inputs_missing_team_ids(self):
        """Test validation failure when team_ids missing."""
        with pytest.raises(SkillError) as exc_info:
            self.skill.validate_inputs(repo_paths=["/repo1"])

        assert "At least one team_id must be specified" in str(exc_info.value)
        assert exc_info.value.error_code == "INVALID_PARAMETERS"

    def test_validate_inputs_missing_repo_paths(self):
        """Test validation failure when repo_paths missing."""
        with pytest.raises(SkillError) as exc_info:
            self.skill.validate_inputs(team_ids=["team1"])

        assert "At least one repository path must be specified" in str(exc_info.value)

    def test_validate_inputs_invalid_days(self):
        """Test validation failure for invalid days parameter."""
        invalid_days_values = [-1, 0, 366, "invalid"]

        for invalid_days in invalid_days_values:
            with pytest.raises(SkillError) as exc_info:
                self.skill.validate_inputs(
                    team_ids=["team1"],
                    repo_paths=["/repo1"],
                    days=invalid_days
                )

            assert "Days parameter must be between 1 and 365" in str(exc_info.value)

    def test_permission_validation_success(self):
        """Test successful permission validation."""
        assert self.skill.validate_permissions(self.valid_context) is True

    def test_permission_validation_failure(self):
        """Test permission validation failure."""
        invalid_context = ExecutionContext(
            user_id="test_user",
            user_role="individual_contributor",
            team_ids=["team1"],
            organization_id="test_org",
            permissions=["read_own_metrics"],  # Missing required permissions
            request_id="test_request_002"
        )

        assert self.skill.validate_permissions(invalid_context) is False

    @patch('skills.team_performance.Repo')
    @pytest.mark.asyncio
    async def test_analyze_git_repositories_success(self, mock_repo):
        """Test successful Git repository analysis."""
        # Mock Git repository and commits
        mock_commit = Mock()
        mock_commit.hexsha = "abcd1234567890"
        mock_commit.author.name = "John Doe"
        mock_commit.author.email = "john@company.com"
        mock_commit.message = "Fix authentication bug"
        mock_commit.authored_datetime = datetime.utcnow() - timedelta(days=1)
        mock_commit.stats.files = {"file1.py": {}, "file2.py": {}}
        mock_commit.stats.total = {
            "insertions": 15,
            "deletions": 5,
            "lines": 20
        }

        mock_repo_instance = Mock()
        mock_repo_instance.iter_commits.return_value = [mock_commit]
        mock_repo.return_value = mock_repo_instance

        # Test repository analysis
        result = await self.skill._analyze_git_repositories(
            repo_paths=["/test/repo"],
            days=30,
            team_ids=["team1"]
        )

        assert result["total_commits"] == 1
        assert result["unique_contributors"] == 1
        assert len(result["commits_data"]) == 1
        assert result["average_files_per_commit"] == 2
        assert result["average_lines_per_commit"] == 20

    @pytest.mark.asyncio
    async def test_analyze_git_repositories_empty(self):
        """Test Git analysis with no commits."""
        with patch('skills.team_performance.Repo') as mock_repo:
            mock_repo_instance = Mock()
            mock_repo_instance.iter_commits.return_value = []
            mock_repo.return_value = mock_repo_instance

            result = await self.skill._analyze_git_repositories(
                repo_paths=["/test/repo"],
                days=30,
                team_ids=["team1"]
            )

            assert result["total_commits"] == 0
            assert result["unique_contributors"] == 0
            assert result["commits_data"] == []

    @pytest.mark.asyncio
    async def test_analyze_velocity_trends(self):
        """Test velocity trend analysis."""
        # Create sample commit data
        base_date = datetime.utcnow()
        sample_commits = []

        # Generate commits over 4 weeks with increasing velocity
        for week in range(4):
            commits_this_week = 5 + week * 2  # Increasing trend
            for i in range(commits_this_week):
                sample_commits.append({
                    "date": base_date - timedelta(days=(week * 7) + i),
                    "lines_changed": 15 + i,
                    "author": f"dev{i % 3}"
                })

        git_metrics = {
            "commits_data": sample_commits,
            "total_commits": len(sample_commits)
        }

        result = await self.skill._analyze_velocity_trends(git_metrics, 28)

        assert "velocity_trend" in result
        assert "velocity_change_percent" in result
        assert "weekly_commit_average" in result
        assert isinstance(result["weekly_commit_average"], (int, float))

    @pytest.mark.asyncio
    async def test_analyze_collaboration(self):
        """Test collaboration analysis."""
        # Create sample data with different contribution patterns
        sample_commits = [
            {"author": "Alice", "message": "Implement user authentication feature"},
            {"author": "Bob", "message": "Fix bug in payment processing"},
            {"author": "Alice", "message": "Add user profile validation"},
            {"author": "Charlie", "message": "Update database schema"},
            {"author": "Bob", "message": "Refactor API endpoints"},
        ]

        git_metrics = {"commits_data": sample_commits}

        result = await self.skill._analyze_collaboration(git_metrics)

        assert "collaboration_score" in result
        assert "unique_contributors" in result
        assert "contribution_distribution" in result
        assert "commit_message_quality_score" in result

        assert result["unique_contributors"] == 3
        assert 1 <= result["collaboration_score"] <= 10

    @pytest.mark.asyncio
    async def test_analyze_team_health(self):
        """Test team health analysis."""
        # Create sample commits with various working patterns
        base_date = datetime.utcnow()
        sample_commits = []

        # Normal working hours commits
        for i in range(10):
            sample_commits.append({
                "date": base_date - timedelta(days=i),
                "hour": 10,  # 10 AM
                "weekday": i % 5,  # Monday to Friday
                "author": "dev1"
            })

        # Weekend commits (should affect health score)
        for i in range(3):
            weekend_date = base_date - timedelta(days=i)
            weekend_date = weekend_date.replace(hour=14)
            sample_commits.append({
                "date": weekend_date,
                "hour": 14,
                "weekday": 5,  # Saturday
                "author": "dev2"
            })

        # Late night commits (should affect health score)
        late_night_date = base_date - timedelta(days=1)
        late_night_date = late_night_date.replace(hour=23)
        sample_commits.append({
            "date": late_night_date,
            "hour": 23,
            "weekday": 2,  # Wednesday
            "author": "dev3"
        })

        # Convert to DataFrame-like structure for testing
        df_data = []
        for commit in sample_commits:
            df_data.append({
                "date": commit["date"],
                "hour": commit.get("hour", commit["date"].hour),
                "weekday": commit.get("weekday", commit["date"].weekday()),
                "author": commit["author"]
            })

        git_metrics = {"commits_data": df_data}

        result = await self.skill._analyze_team_health(git_metrics, include_burnout=True)

        assert "health_status" in result
        assert "health_score" in result
        assert "weekend_work_ratio" in result
        assert "late_night_work_ratio" in result
        assert "burnout_analysis" in result

        # Health score should be affected by weekend and late-night work
        assert 1 <= result["health_score"] <= 10
        assert result["weekend_work_ratio"] > 0
        assert result["late_night_work_ratio"] > 0

    @pytest.mark.asyncio
    async def test_analyze_burnout_risk(self):
        """Test burnout risk analysis."""
        # Create sample data indicating burnout risk
        base_date = datetime.utcnow()
        daily_commits = []

        # High intensity work pattern
        for day in range(10):
            if day < 7:
                # High intensity days
                daily_commits.extend([day] * 15)  # 15 commits per day
            else:
                # Normal days
                daily_commits.extend([day] * 3)   # 3 commits per day

        # Convert to DataFrame format
        df_data = pd.DataFrame({
            "date_only": [base_date.date() - timedelta(days=d) for d in daily_commits]
        })

        result = await self.skill._analyze_burnout_risk(df_data)

        assert "risk_level" in result
        assert "risk_score" in result
        assert "risk_factors" in result
        assert "max_consecutive_high_intensity_days" in result

        # Should detect high intensity pattern
        assert result["risk_score"] > 0
        assert result["max_consecutive_high_intensity_days"] >= 5

    @pytest.mark.asyncio
    async def test_generate_insights(self):
        """Test insight generation from metrics."""
        velocity_metrics = {
            "velocity_trend": "increasing",
            "velocity_change_percent": 15.5
        }

        collaboration_metrics = {
            "collaboration_score": 8,
            "unique_contributors": 4
        }

        health_metrics = {
            "health_status": "good",
            "weekend_work_ratio": 0.05,
            "late_night_work_ratio": 0.02,
            "burnout_analysis": {
                "risk_level": "low",
                "risk_factors": []
            }
        }

        insights = self.skill._generate_insights(
            velocity_metrics, collaboration_metrics, health_metrics
        )

        assert len(insights) > 0
        assert any("increasing" in insight.lower() for insight in insights)
        assert any("collaboration" in insight.lower() for insight in insights)

    @pytest.mark.asyncio
    async def test_generate_recommendations(self):
        """Test recommendation generation."""
        # Scenario with issues requiring recommendations
        velocity_metrics = {
            "velocity_trend": "decreasing",
            "velocity_change_percent": -20.0
        }

        collaboration_metrics = {
            "collaboration_score": 3,  # Poor collaboration
            "distribution_ratio": 5.0   # Unbalanced distribution
        }

        health_metrics = {
            "health_status": "poor",
            "weekend_work_ratio": 0.25,  # High weekend work
            "late_night_work_ratio": 0.15,  # High late-night work
            "burnout_analysis": {
                "risk_level": "high",
                "risk_factors": ["sustained_high_activity"]
            }
        }

        recommendations = self.skill._generate_recommendations(
            velocity_metrics, collaboration_metrics, health_metrics
        )

        assert len(recommendations) > 0

        # Should contain specific recommendations for identified issues
        rec_text = " ".join(recommendations).lower()
        assert "velocity" in rec_text or "workload" in rec_text
        assert "weekend" in rec_text or "late-night" in rec_text

    def test_get_parameter_schema(self):
        """Test parameter schema generation."""
        schema = self.skill._get_parameter_schema()

        assert schema["type"] == "object"
        assert "properties" in schema
        assert "required" in schema

        # Check required parameters
        required_params = schema["required"]
        assert "team_ids" in required_params
        assert "repo_paths" in required_params

        # Check parameter definitions
        properties = schema["properties"]
        assert "team_ids" in properties
        assert "repo_paths" in properties
        assert "days" in properties
        assert "include_individual_metrics" in properties

        # Check parameter types
        assert properties["team_ids"]["type"] == "array"
        assert properties["days"]["type"] == "integer"
        assert properties["include_individual_metrics"]["type"] == "boolean"

    @pytest.mark.asyncio
    async def test_execute_safe_with_permission_error(self):
        """Test safe execution with permission errors."""
        # Context without required permissions
        invalid_context = ExecutionContext(
            user_id="unauthorized_user",
            user_role="individual_contributor",
            team_ids=["team1"],
            organization_id="test_org",
            permissions=["read_own_metrics"],  # Missing required permissions
            request_id="test_request_unauthorized"
        )

        with pytest.raises(SkillError) as exc_info:
            await self.skill.execute_safe(
                invalid_context,
                team_ids=["team1"],
                repo_paths=["/repo1"]
            )

        assert "Insufficient permissions" in str(exc_info.value)
        assert exc_info.value.error_code == "AUTH_INSUFFICIENT_PERMISSIONS"

    @pytest.mark.asyncio
    async def test_execute_safe_with_validation_error(self):
        """Test safe execution with input validation errors."""
        with pytest.raises(SkillError) as exc_info:
            await self.skill.execute_safe(
                self.valid_context,
                team_ids=[],  # Invalid: empty team_ids
                repo_paths=["/repo1"]
            )

        assert "At least one team_id must be specified" in str(exc_info.value)
        assert exc_info.value.error_code == "INVALID_PARAMETERS"

    @pytest.mark.asyncio
    async def test_individual_metrics_permission_check(self):
        """Test individual metrics require elevated permissions."""
        # Context without individual performance permission
        context_without_individual = ExecutionContext(
            user_id="team_lead",
            user_role="team_lead",
            team_ids=["team1"],
            organization_id="test_org",
            permissions=[
                "read_team_metrics",
                "access_git_repositories",
                "view_team_performance"
                # Missing "view_individual_performance"
            ],
            request_id="test_individual_perms"
        )

        # Mock the execute method to test permission logic
        with patch.object(self.skill, '_analyze_git_repositories') as mock_git_analysis:
            mock_git_analysis.return_value = {
                "commits_data": [],
                "total_commits": 0,
                "unique_contributors": 0,
                "daily_activity": {}
            }

            with patch.object(self.skill, '_analyze_velocity_trends') as mock_velocity:
                mock_velocity.return_value = {"velocity_trend": "stable"}

                with patch.object(self.skill, '_analyze_collaboration') as mock_collaboration:
                    mock_collaboration.return_value = {"collaboration_score": 5}

                    with patch.object(self.skill, '_analyze_team_health') as mock_health:
                        mock_health.return_value = {"health_status": "good"}

                        result = await self.skill.execute(
                            context_without_individual,
                            team_ids=["team1"],
                            repo_paths=["/repo1"],
                            include_individual_metrics=True  # Should be ignored
                        )

                        # Individual metrics should not be included in result
                        assert "individual_metrics" not in result.data

    @pytest.mark.asyncio
    async def test_performance_requirements(self):
        """Test that analysis completes within performance requirements."""
        # Create minimal test data for performance testing
        with patch.object(self.skill, '_analyze_git_repositories') as mock_git:
            mock_git.return_value = {
                "commits_data": [{"author": "test", "date": datetime.utcnow()}],
                "total_commits": 1,
                "unique_contributors": 1,
                "daily_activity": {}
            }

            start_time = datetime.utcnow()

            result = await self.skill.execute_safe(
                self.valid_context,
                team_ids=["team1"],
                repo_paths=["/test/repo"]
            )

            execution_time = (datetime.utcnow() - start_time).total_seconds()

            # Should complete within reasonable time (5 seconds for test)
            assert execution_time < 5.0
            assert result.execution_time_ms is not None
            assert result.execution_time_ms < 5000

    def test_security_level_compliance(self):
        """Test security level compliance for sensitive data."""
        # Skill should be marked as CONFIDENTIAL due to performance data
        assert self.skill.security_level == SecurityLevel.CONFIDENTIAL

        # Required permissions should include sensitive data access
        required_perms = self.skill.required_permissions
        assert "read_team_metrics" in required_perms
        assert "view_team_performance" in required_perms

    @pytest.mark.asyncio
    async def test_audit_logging(self):
        """Test that skill execution is properly audited."""
        with patch.object(self.skill, 'logger') as mock_logger:
            with patch.object(self.skill, '_analyze_git_repositories') as mock_git:
                mock_git.return_value = {
                    "commits_data": [],
                    "total_commits": 0,
                    "unique_contributors": 0,
                    "daily_activity": {}
                }

                await self.skill.execute_safe(
                    self.valid_context,
                    team_ids=["team1"],
                    repo_paths=["/test/repo"]
                )

                # Verify audit logging calls
                mock_logger.info.assert_called()
                log_calls = [call.args[0] for call in mock_logger.info.call_args_list]

                # Should log execution start
                assert any("Starting team performance analysis" in call for call in log_calls)


# Integration tests with temporary Git repositories
class TestTeamPerformanceIntegration:
    """Integration tests using real but temporary Git repositories."""

    @pytest.fixture
    def temp_git_repo(self):
        """Create a temporary Git repository for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "test_repo"
            repo_path.mkdir()

            # Initialize Git repository
            os.system(f"cd {repo_path} && git init")
            os.system(f"cd {repo_path} && git config user.email 'test@example.com'")
            os.system(f"cd {repo_path} && git config user.name 'Test User'")

            # Create some test files and commits
            test_file = repo_path / "test.py"
            test_file.write_text("print('Hello, World!')")

            os.system(f"cd {repo_path} && git add .")
            os.system(f"cd {repo_path} && git commit -m 'Initial commit'")

            yield str(repo_path)

    @pytest.mark.asyncio
    async def test_real_git_analysis(self, temp_git_repo):
        """Test analysis with a real Git repository."""
        skill = TeamPerformanceAnalytics(
            name="integration_test",
            category=TeamPerformanceAnalytics.SkillCategory.TEAM_PERFORMANCE
        )

        context = ExecutionContext(
            user_id="integration_test",
            user_role="senior_manager",
            team_ids=["test_team"],
            organization_id="test_org",
            permissions=[
                "read_team_metrics",
                "access_git_repositories",
                "view_team_performance"
            ],
            request_id="integration_test_001"
        )

        result = await skill.execute(
            context,
            team_ids=["test_team"],
            repo_paths=[temp_git_repo],
            days=30
        )

        assert result.success is True
        assert result.data["team_summary"]["total_commits"] >= 1
        assert len(result.insights) > 0