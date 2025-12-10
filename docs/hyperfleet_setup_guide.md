# HyperFleet JIRA Integration Setup Guide

This guide helps you set up the Claude Skills framework to work with your HyperFleet project at Red Hat's JIRA instance (https://issues.redhat.com/projects/HYPERFLEET).

## Quick Start

### 1. Install Prerequisites

```bash
# Install jira-cli (choose one method)
npm install -g @atlassian/jira-cli
# OR
brew install jira-cli

# Verify installation
jira version
```

### 2. Configure JIRA CLI for Red Hat

```bash
# Set Red Hat JIRA server
jira config set server https://issues.redhat.com

# Set your Red Hat username
jira config set username your.username@redhat.com

# Set authentication (use API token for security)
jira config set password YOUR_API_TOKEN
```

**🔐 Getting Your API Token:**
1. Go to https://issues.redhat.com/secure/ViewProfile.jspa?selectedTab=com.atlassian.pats.pats-plugin:jira-user-personal-access-tokens
2. Click "Create token"
3. Give it a name like "Claude Skills"
4. Copy the generated token
5. Use this token as your password in the CLI

### 3. Test Connection

```bash
# Test general access
jira project list

# Test HyperFleet project access
jira issue list -q "project = HYPERFLEET" --limit 5

# Test with specific query
jira issue list -q "project = HYPERFLEET AND status = 'In Progress'" --csv
```

### 4. Configure Claude Skills

```bash
# Store credentials securely
python -c "
from config.hyperfleet_jira_config import HyperFleetJiraConfig
HyperFleetJiraConfig.set_credentials('your.username@redhat.com', 'your_api_token')
print('Credentials stored successfully')
"

# Verify configuration
python -c "
from config.hyperfleet_jira_config import HyperFleetJiraConfig
config = HyperFleetJiraConfig()
validation = config.validate_configuration()
print('Configuration validation:', validation)
"
```

## Usage Examples

### Basic Team Analysis

```bash
# Analyze current HyperFleet team capacity
python cli.py execute jira_export \
  --param export_type="team_capacity" \
  --param projects='["HYPERFLEET"]' \
  --param days=30

# Current sprint analysis
python cli.py execute jira_export \
  --param export_type="sprint_analysis" \
  --param projects='["HYPERFLEET"]' \
  --param output_format="both"
```

### Security and Compliance

```bash
# Track security issues and vulnerabilities
python cli.py execute jira_export \
  --param export_type="vulnerability_tracking" \
  --param projects='["HYPERFLEET"]' \
  --param days=90
```

### Custom Analysis

```bash
# Analyze specific team member's workload
python cli.py execute jira_export \
  --param export_type="custom_query" \
  --param projects='["HYPERFLEET"]' \
  --param custom_jql="project = HYPERFLEET AND assignee = 'your.name@redhat.com'"

# Analyze critical and blocker items
python cli.py execute jira_export \
  --param export_type="custom_query" \
  --param projects='["HYPERFLEET"]' \
  --param custom_jql="project = HYPERFLEET AND priority in (Blocker, Critical) AND status != Closed"
```

## HyperFleet-Specific JQL Queries

Here are pre-built queries optimized for HyperFleet project management:

### Team Management Queries

```sql
-- Current team workload
project = HYPERFLEET AND status = "In Progress" AND assignee is not EMPTY

-- Unassigned work needing attention
project = HYPERFLEET AND assignee is EMPTY AND status not in (Resolved, Closed)

-- Overdue items requiring escalation
project = HYPERFLEET AND due < now() AND status not in (Resolved, Closed)

-- Critical issues needing immediate attention
project = HYPERFLEET AND priority in (Blocker, Critical) AND status not in (Resolved, Closed)
```

### Sprint and Planning Queries

```sql
-- Current sprint work
project = HYPERFLEET AND sprint in openSprints()

-- Backlog prioritization
project = HYPERFLEET AND status = "To Do" ORDER BY priority DESC

-- Items without fix version (needs planning)
project = HYPERFLEET AND fixVersion is EMPTY AND status != Closed
```

### Security and Quality Queries

```sql
-- Security-related issues
project = HYPERFLEET AND (priority = Critical OR issuetype = "Security Bug" OR summary ~ "CVE") AND status not in (Resolved, Closed)

-- Recent bugs for quality analysis
project = HYPERFLEET AND issuetype = Bug AND created >= -14d

-- Test and quality issues
project = HYPERFLEET AND issuetype in (Bug, Test) AND status != Closed
```

## Python API Usage

### Basic Usage

```python
import asyncio
from core import SkillManager, ExecutionContext

async def analyze_hyperfleet_team():
    manager = SkillManager()

    context = ExecutionContext(
        user_id="hyperfleet_manager",
        user_role="senior_manager",
        team_ids=["hyperfleet"],
        organization_id="redhat",
        permissions=[
            "access_jira_data",
            "export_project_metrics",
            "view_team_assignments"
        ],
        request_id="weekly_analysis"
    )

    # Analyze team capacity
    result = await manager.execute_skill(
        "jira_export",
        context,
        export_type="team_capacity",
        projects=["HYPERFLEET"],
        days=30
    )

    print("Team Capacity Analysis:")
    for insight in result.insights:
        print(f"  • {insight}")

    for recommendation in result.recommendations:
        print(f"  → {recommendation}")

# Run the analysis
asyncio.run(analyze_hyperfleet_team())
```

### Advanced Custom Analysis

```python
async def custom_hyperfleet_analysis():
    manager = SkillManager()
    context = # ... (same as above)

    # Custom query for specific analysis
    custom_jql = '''
    project = HYPERFLEET AND
    status = "In Progress" AND
    priority in (Blocker, Critical) AND
    created >= -30d
    '''

    result = await manager.execute_skill(
        "jira_export",
        context,
        export_type="custom_query",
        projects=["HYPERFLEET"],
        custom_jql=custom_jql,
        include_capacity_analysis=True,
        output_format="both"
    )

    return result
```

## Custom Field Configuration

Your JIRA instance may have custom fields. Here's how to find and configure them:

### Finding Custom Field IDs

```bash
# Method 1: Use JIRA REST API
curl -u username:token "https://issues.redhat.com/rest/api/2/field" | \
  jq '.[] | select(.custom==true) | {name, id}'

# Method 2: Check an issue's JSON
jira issue get HYPERFLEET-1 --raw | \
  jq '.fields | keys | map(select(startswith("customfield")))'

# Method 3: Use Claude Skills helper
python -c "
from config.hyperfleet_jira_config import get_hyperfleet_custom_fields
print(get_hyperfleet_custom_fields())
"
```

### Update Configuration

Edit `config/hyperfleet_jira_config.py` with your actual custom field IDs:

```python
CUSTOM_FIELDS = {
    "activity_type": "customfield_XXXXX",  # Replace XXXXX with actual ID
    "story_points": "customfield_10004",   # Common ID for story points
    "epic_link": "customfield_10014",      # Common ID for epic link
    "sprint": "customfield_10020",         # Common ID for sprint
    "team": "customfield_YYYYY",           # Replace YYYYY if you have team field
}
```

## Troubleshooting

### Common Issues

#### 1. Authentication Failed

```bash
Error: Authentication failed
```

**Solutions:**
- Verify your API token is correct
- Check username format (use full email: your.name@redhat.com)
- Ensure you have access to the HyperFleet project
- Try logging into https://issues.redhat.com manually first

#### 2. JIRA CLI Not Found

```bash
Error: jira command not found
```

**Solutions:**
```bash
# Install via npm
npm install -g @atlassian/jira-cli

# Or via Homebrew (macOS)
brew install jira-cli

# Verify installation
which jira
jira version
```

#### 3. Project Access Denied

```bash
Error: Project 'HYPERFLEET' does not exist or you don't have permission
```

**Solutions:**
- Verify you're a member of the HyperFleet project
- Check project key spelling (should be "HYPERFLEET")
- Contact project admin for access
- Try accessing via web UI first

#### 4. Custom Fields Not Found

```bash
Warning: Custom field customfield_XXXXX not found
```

**Solutions:**
- Find actual custom field IDs using methods above
- Update configuration file with correct IDs
- Some fields may not exist in your instance

### Debug Mode

Enable detailed logging for troubleshooting:

```bash
# Run with debug mode
python cli.py --debug execute jira_export \
  --param export_type="team_capacity" \
  --param projects='["HYPERFLEET"]'

# Check logs
tail -f logs/claude-skills.log
```

### Validate Setup

```bash
# Run validation script
python -c "
from config.hyperfleet_jira_config import HyperFleetJiraConfig
config = HyperFleetJiraConfig()

print('🔧 HyperFleet JIRA Configuration Validation')
print('=' * 50)

validation = config.validate_configuration()
for item, status in validation.items():
    icon = '✅' if status else '❌'
    print(f'{icon} {item.replace(\"_\", \" \").title()}')

if all(validation.values()):
    print('\\n🎉 Configuration is complete!')
else:
    print('\\n⚠️ Some configuration items need attention.')
"
```

## Integration with Existing Workflows

### Weekly Team Reviews

```bash
#!/bin/bash
# weekly_hyperfleet_review.sh

echo "📊 Weekly HyperFleet Team Review - $(date)"
echo "=" * 50

# Team capacity
echo "🏃 Team Capacity:"
python cli.py execute jira_export \
  --param export_type="team_capacity" \
  --param projects='["HYPERFLEET"]' \
  --param days=7

# Critical issues
echo "🚨 Critical Issues:"
python cli.py execute jira_export \
  --param export_type="custom_query" \
  --param projects='["HYPERFLEET"]' \
  --param custom_jql="project = HYPERFLEET AND priority in (Blocker, Critical) AND status != Closed"

# Security status
echo "🔒 Security Status:"
python cli.py execute jira_export \
  --param export_type="vulnerability_tracking" \
  --param projects='["HYPERFLEET"]' \
  --param days=30
```

### CI/CD Integration

Add to your pipeline for automated reporting:

```yaml
# .github/workflows/hyperfleet-metrics.yml
name: HyperFleet Metrics

on:
  schedule:
    - cron: '0 9 * * MON'  # Every Monday at 9 AM

jobs:
  metrics:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3

    - name: Setup Python
      uses: actions/setup-python@v3
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: pip install -r requirements.txt

    - name: Generate HyperFleet metrics
      run: python scripts/generate_weekly_metrics.py
      env:
        JIRA_USERNAME: ${{ secrets.JIRA_USERNAME }}
        JIRA_TOKEN: ${{ secrets.JIRA_TOKEN }}
```

## Security Best Practices

### 1. Credential Security

- ✅ Store credentials in OS keyring (not environment variables)
- ✅ Use API tokens instead of passwords
- ✅ Rotate tokens regularly (quarterly)
- ✅ Limit token scope to minimum required permissions

### 2. Data Protection

- ✅ Export files are stored locally with restricted permissions
- ✅ No sensitive data logged in debug mode
- ✅ Audit trail for all JIRA access
- ✅ Data retention policies respected

### 3. Access Control

- ✅ Role-based permissions for different export types
- ✅ Project access validation before queries
- ✅ User context tracking for all operations

## Getting Help

### Resources

1. **Claude Skills Documentation**: See `docs/user_guide.md`
2. **JIRA CLI Documentation**: https://github.com/atlassian/jira-cli
3. **Red Hat JIRA**: https://issues.redhat.com
4. **HyperFleet Project**: https://issues.redhat.com/projects/HYPERFLEET

### Support Contacts

- **Claude Skills Issues**: Create issue in this repository
- **JIRA Access Issues**: Contact your Red Hat IT support
- **HyperFleet Project Access**: Contact HyperFleet project administrators

## Next Steps

1. **Complete Setup**: Follow the installation steps above
2. **Run Examples**: Try the example commands and scripts
3. **Customize Queries**: Adapt JQL queries for your specific needs
4. **Integrate Workflows**: Add to your existing team processes
5. **Monitor and Iterate**: Use insights to improve team performance

---

🎉 **You're ready to use Claude Skills with HyperFleet!**

Start with the basic team capacity analysis and expand from there based on your management needs.