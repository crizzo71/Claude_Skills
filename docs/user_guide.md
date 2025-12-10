# Claude Skills User Guide

## Overview

Claude Skills for Engineering Management provides intelligent automation and insights for Senior Engineering Managers overseeing multiple teams. This guide covers installation, configuration, and usage for maximum effectiveness.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Available Skills](#available-skills)
5. [Usage Examples](#usage-examples)
6. [Security Considerations](#security-considerations)
7. [Troubleshooting](#troubleshooting)
8. [Advanced Usage](#advanced-usage)

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd claude-skills

# Install dependencies
pip install -r requirements.txt

# Verify installation
python cli.py status
```

### 2. Basic Configuration

```bash
# Check current configuration
python cli.py config

# List available skills
python cli.py list-skills

# Get help for a specific skill
python cli.py info team_performance
```

### 3. Your First Analysis

```bash
# Analyze team performance
python cli.py execute team_performance \
  --team-ids frontend_team \
  --param repo_paths='["/path/to/repo1", "/path/to/repo2"]' \
  --param days=30

# Analyze code quality
python cli.py execute code_quality \
  --param repo_path="/path/to/your/repo" \
  --param languages='["python", "javascript"]'
```

## Installation

### Prerequisites

- Python 3.9 or higher
- Git access to repositories you want to analyze
- Optional: Jira, Slack access tokens for enhanced features

### Dependencies

The framework requires several Python packages for different functionality:

```bash
# Core framework
pip install pydantic click rich typer

# Data analysis
pip install pandas numpy plotly seaborn scikit-learn

# Integrations
pip install GitPython httpx python-dotenv PyJWT authlib
pip install pygithub jira-python slack-sdk

# Development tools
pip install pytest black flake8 mypy
```

### Installation Methods

#### Method 1: Development Installation

```bash
# Clone repository
git clone <repository-url>
cd claude-skills

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e .
```

#### Method 2: Production Installation

```bash
# Install from package (when available)
pip install claude-skills-management

# Or install from requirements
pip install -r requirements.txt
```

## Configuration

### Environment Setup

Create a `.env` file in the project root:

```bash
# Database configuration
DB_DATABASE_URL=sqlite:///./data/skills.db

# Git integration
GIT_DEFAULT_ORG=your-organization
GIT_RATE_LIMIT_REQUESTS_PER_HOUR=4000

# Jira integration (optional)
JIRA_BASE_URL=https://your-company.atlassian.net
JIRA_DEFAULT_PROJECT=ENG
JIRA_MAX_RESULTS=1000

# Slack integration (optional)
SLACK_DEFAULT_CHANNEL=#engineering

# Security settings
SECURITY_SESSION_TIMEOUT_HOURS=4
SECURITY_DATA_RETENTION_MONTHS=18
SECURITY_AUDIT_LOG_LEVEL=INFO

# Performance settings
MAX_CONCURRENT_EXECUTIONS=5
SKILL_TIMEOUT_SECONDS=300
```

### Credential Configuration

For security, credentials are stored in the OS keychain:

#### GitHub Token

```bash
# Store GitHub token securely
python -c "import keyring; keyring.set_password('claude-skills', 'github_token', 'your_github_token')"
```

#### Jira Credentials

```bash
# Store Jira credentials
python -c "import keyring; keyring.set_password('claude-skills', 'jira_username', 'your_username')"
python -c "import keyring; keyring.set_password('claude-skills', 'jira_token', 'your_api_token')"
```

#### Slack Token

```bash
# Store Slack bot token
python -c "import keyring; keyring.set_password('claude-skills', 'slack_bot_token', 'xoxb-your-token')"
```

### Validation

Verify your configuration:

```bash
python cli.py status
python cli.py config
```

## Available Skills

### 1. Team Performance Analytics (`team_performance`)

**Purpose**: Analyze team productivity, velocity, and health metrics.

**Key Features**:
- Git commit analysis and velocity trends
- Collaboration pattern assessment
- Burnout risk detection
- Individual performance metrics (with permissions)

**Required Integrations**: Git

**Example Usage**:
```bash
python cli.py execute team_performance \
  --team-ids team1,team2 \
  --param repo_paths='["/repo1", "/repo2"]' \
  --param days=30 \
  --param include_burnout_analysis=true
```

**Parameters**:
- `team_ids` (required): List of team identifiers
- `repo_paths` (required): List of Git repository paths
- `days`: Analysis period in days (default: 30)
- `include_individual_metrics`: Include individual contributor data (requires permissions)
- `include_burnout_analysis`: Include burnout risk assessment (default: true)
- `generate_visualizations`: Create performance charts (default: true)

### 2. Code Quality Assessment (`code_quality`)

**Purpose**: Analyze codebase quality, technical debt, and maintainability.

**Key Features**:
- Complexity analysis and function length validation (CLAUDE.md compliance)
- Code duplication detection
- Security pattern analysis
- Maintainability scoring
- Documentation coverage assessment

**Required Integrations**: Git

**Example Usage**:
```bash
python cli.py execute code_quality \
  --param repo_path="/path/to/repo" \
  --param languages='["python", "javascript"]' \
  --param analyze_complexity=true \
  --param severity_threshold="medium"
```

**Parameters**:
- `repo_path` (required): Repository path to analyze
- `languages`: Programming languages to analyze (default: ["python"])
- `include_tests`: Include test files in analysis (default: true)
- `analyze_complexity`: Include complexity analysis (default: true)
- `analyze_duplication`: Include duplication analysis (default: true)
- `generate_recommendations`: Generate improvement recommendations (default: true)
- `severity_threshold`: Minimum issue severity ("low", "medium", "high")
- `exclude_patterns`: File patterns to exclude from analysis

## Usage Examples

### Scenario 1: Weekly Team Health Check

```bash
#!/bin/bash
# weekly_health_check.sh

echo "🏥 Weekly Team Health Check"

# Analyze team performance
python cli.py execute team_performance \
  --user-role senior_manager \
  --team-ids frontend,backend,devops \
  --param repo_paths='["/repos/app", "/repos/api", "/repos/infra"]' \
  --param days=7 \
  --param include_burnout_analysis=true

# Analyze code quality trends
python cli.py execute code_quality \
  --param repo_path="/repos/app" \
  --param languages='["python", "javascript"]' \
  --param severity_threshold="medium"

echo "✅ Health check complete - review results and recommendations"
```

### Scenario 2: Sprint Retrospective Analysis

```python
#!/usr/bin/env python3
# sprint_retro_analysis.py

import asyncio
from datetime import datetime, timedelta
from core import SkillManager, ExecutionContext

async def sprint_retrospective():
    """Analyze team performance for sprint retrospective."""

    manager = SkillManager()

    # Last 2 weeks (typical sprint length)
    context = ExecutionContext(
        user_id="engineering_manager",
        user_role="senior_manager",
        team_ids=["frontend", "backend"],
        organization_id="company",
        permissions=[
            "read_all_team_metrics",
            "view_team_performance",
            "access_git_repositories"
        ],
        request_id=f"retro_{datetime.now().strftime('%Y%m%d')}"
    )

    # Analyze team performance
    result = await manager.execute_skill(
        "team_performance",
        context,
        team_ids=["frontend", "backend"],
        repo_paths=["/repos/main", "/repos/api"],
        days=14,  # 2-week sprint
        include_individual_metrics=False,  # Team-focused for retro
        include_burnout_analysis=True
    )

    print("📊 Sprint Retrospective Analysis")
    print("=" * 50)

    for insight in result.insights:
        print(f"💡 {insight}")

    print("\n📋 Action Items:")
    for rec in result.recommendations:
        print(f"• {rec}")

if __name__ == "__main__":
    asyncio.run(sprint_retrospective())
```

### Scenario 3: Code Review Automation

```python
# integrate with PR workflow
from core import SkillManager, ExecutionContext

async def automated_code_review(pr_repo_path, pr_branch):
    """Automated code quality check for pull requests."""

    manager = SkillManager()
    context = ExecutionContext(
        user_id="ci_system",
        user_role="team_lead",
        team_ids=["development"],
        organization_id="company",
        permissions=["read_codebase", "execute_quality_analysis"],
        request_id=f"pr_check_{datetime.now().timestamp()}"
    )

    result = await manager.execute_skill(
        "code_quality",
        context,
        repo_path=pr_repo_path,
        languages=["python", "javascript"],
        severity_threshold="high",  # Only critical issues for PR blocking
        exclude_patterns=["test_", "migration_"]
    )

    # Check if quality score meets threshold
    quality_score = result.data.get("analysis_summary", {}).get("overall_quality_score", 0)

    if quality_score < 70:
        print(f"❌ PR blocked - Quality score: {quality_score}/100")
        for rec in result.recommendations:
            if rec.startswith("CRITICAL") or rec.startswith("URGENT"):
                print(f"🚨 {rec}")
        return False
    else:
        print(f"✅ PR approved - Quality score: {quality_score}/100")
        return True
```

## Security Considerations

### Data Protection

- **Credential Security**: All API tokens stored in OS keychain, never in code
- **Data Encryption**: Team metrics encrypted at rest using AES-256
- **Access Control**: Role-based permissions for sensitive data access
- **Audit Logging**: All skill executions logged for compliance

### Permission Model

```python
# Role-based access control
PERMISSIONS = {
    "senior_manager": [
        "read_all_team_metrics",
        "view_individual_performance",  # Sensitive individual data
        "execute_cross_team_analysis",
        "access_strategic_reports"
    ],
    "team_lead": [
        "read_own_team_metrics",
        "view_team_performance",
        "execute_team_analysis"
    ],
    "individual_contributor": [
        "read_own_metrics",
        "execute_personal_analysis"
    ]
}
```

### Compliance Features

- **Data Retention**: Configurable retention policies
- **Right to Deletion**: Complete data removal capabilities
- **Privacy Protection**: Individual data anonymization in reports
- **Consent Management**: Opt-in for performance tracking

## Troubleshooting

### Common Issues

#### 1. Integration Not Configured

```
❌ Error: Required integrations not configured: ['git']
```

**Solution**:
```bash
# Store GitHub token
python -c "import keyring; keyring.set_password('claude-skills', 'github_token', 'your_token')"

# Verify configuration
python cli.py status
```

#### 2. Repository Access Denied

```
❌ Error: Could not access repository: Permission denied
```

**Solution**:
- Verify repository paths are correct
- Ensure Git credentials have read access
- Check file system permissions

#### 3. Function Length Violations

```
🚨 Found 15 functions exceeding 20-line limit (CLAUDE.md requirement)
```

**Solution**:
This is a deliberate enforcement of CLAUDE.md requirements. Refactor long functions:

```python
# Bad: Long function (>20 lines)
def process_user_data_and_generate_report_and_send_email():
    # 30+ lines of mixed responsibilities
    pass

# Good: Refactored into focused functions (<20 lines each)
def validate_user_data(data):
    # 8 lines of validation logic
    pass

def generate_user_report(data):
    # 12 lines of report generation
    pass

def send_report_email(report):
    # 6 lines of email sending
    pass
```

#### 4. Performance Issues

```
⚠️ Skill execution timed out after 300 seconds
```

**Solution**:
- Reduce analysis scope (fewer days, smaller repositories)
- Increase timeout in configuration
- Exclude large binary files or generated code

### Debug Mode

Enable detailed logging for troubleshooting:

```bash
# Run with debug mode
python cli.py --debug execute team_performance --param repo_paths='["./"]'

# Check logs
tail -f logs/claude-skills.log
```

### Getting Help

1. **Check Status**: `python cli.py status`
2. **Validate Config**: `python cli.py config`
3. **Skill Documentation**: `python cli.py info <skill_name>`
4. **Debug Logs**: Enable `--debug` flag
5. **GitHub Issues**: Report issues at project repository

## Advanced Usage

### Custom Skills Development

Create custom skills by extending the `SkillBase` class:

```python
from core.skill_base import SkillBase, SkillResult, SkillCategory

class CustomAnalysisSkill(SkillBase):
    def __init__(self):
        super().__init__(
            name="custom_analysis",
            category=SkillCategory.TEAM_PERFORMANCE
        )

    @property
    def description(self) -> str:
        return "Custom analysis for specific business needs"

    @property
    def required_permissions(self) -> List[str]:
        return ["read_custom_data"]

    async def execute(self, context, **kwargs):
        # Implementation here
        return SkillResult(
            skill_name=self.name,
            category=self.category,
            success=True,
            data={"custom_metric": 42},
            insights=["Custom insight generated"],
            recommendations=["Custom recommendation"]
        )
```

### Automated Reporting

Set up automated weekly reports:

```python
# weekly_reports.py
import asyncio
import schedule
from datetime import datetime

async def generate_weekly_report():
    """Generate automated weekly team report."""
    manager = SkillManager()
    # Implementation here

# Schedule weekly reports
schedule.every().monday.at("09:00").do(lambda: asyncio.run(generate_weekly_report()))
```

### Integration with CI/CD

Integrate quality checks into your deployment pipeline:

```yaml
# .github/workflows/quality-check.yml
name: Code Quality Check

on:
  pull_request:
    branches: [ main ]

jobs:
  quality-analysis:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v3
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt

    - name: Run quality analysis
      run: |
        python cli.py execute code_quality \
          --param repo_path="." \
          --param severity_threshold="high"

    - name: Check quality score
      run: |
        # Fail if quality score below threshold
        python scripts/check_quality_gate.py
```

### Performance Optimization

For large-scale analysis:

```python
# Parallel analysis for multiple repositories
import asyncio

async def analyze_multiple_repos(repo_list):
    """Analyze multiple repositories in parallel."""

    tasks = []
    for repo_path in repo_list:
        task = manager.execute_skill(
            "code_quality",
            context,
            repo_path=repo_path
        )
        tasks.append(task)

    # Execute all analyses in parallel
    results = await asyncio.gather(*tasks, return_exceptions=True)

    return results
```

---

For more information, see:
- [Architecture Documentation](architecture.md)
- [API Reference](api_reference.md)
- [Development Guide](development.md)
- [Security Guide](../SECURITY.md)