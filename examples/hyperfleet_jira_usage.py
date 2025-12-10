#!/usr/bin/env python3
"""
HyperFleet JIRA Export Examples

Examples specifically for the HyperFleet project at Red Hat using
https://issues.redhat.com/projects/HYPERFLEET

Author: Engineering Management Tools Team
Created: 2024-12-09

Usage:
    python examples/hyperfleet_jira_usage.py

Requirements:
    - jira-cli configured for issues.redhat.com
    - Access to HYPERFLEET project
"""

import asyncio
import json
from datetime import datetime

from core import SkillManager, ExecutionContext


async def demonstrate_hyperfleet_jira_exports():
    """Demonstrate JIRA export capabilities for HyperFleet project."""

    print("🚀 HyperFleet JIRA Export Examples")
    print("=" * 60)

    # Initialize skill manager
    manager = SkillManager()

    # Create execution context for HyperFleet engineering manager
    context = ExecutionContext(
        user_id="hyperfleet_manager",
        user_role="senior_manager",
        team_ids=["hyperfleet_team"],
        organization_id="redhat",
        permissions=[
            "access_jira_data",
            "export_project_metrics",
            "view_team_assignments",
            "read_all_team_metrics"
        ],
        request_id=f"hyperfleet_demo_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )

    # Example 1: Current Team Capacity Analysis
    print("\n" + "="*60)
    print("📊 Example 1: HyperFleet Team Capacity Analysis")
    print("="*60)

    try:
        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="team_capacity",
            projects=["HYPERFLEET"],
            days=30,
            include_activity_types=True,
            include_capacity_analysis=True,
            output_format="json"
        )

        print(f"✅ Team capacity analysis completed in {result.execution_time_ms}ms")

        # Display summary
        summary = result.data.get("export_summary", {})
        print(f"\n📋 Analysis Summary:")
        print(f"  • Total active items: {summary.get('total_issues', 0)}")
        print(f"  • Analysis period: {summary.get('analysis_period_days', 0)} days")

        # Display insights
        print(f"\n🔍 Key Insights:")
        for i, insight in enumerate(result.insights, 1):
            print(f"  {i}. {insight}")

        # Display recommendations
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(result.recommendations, 1):
            print(f"  {i}. {rec}")

    except Exception as e:
        print(f"❌ Team capacity analysis failed: {e}")

    # Example 2: Sprint Analysis for Current Sprint
    print("\n" + "="*60)
    print("🏃 Example 2: HyperFleet Sprint Analysis")
    print("="*60)

    try:
        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="sprint_analysis",
            projects=["HYPERFLEET"],
            include_capacity_analysis=True,
            output_format="both"  # JSON and CSV
        )

        print(f"✅ Sprint analysis completed in {result.execution_time_ms}ms")

        # Display sprint health
        analysis = result.data.get("analysis_results", {})
        sprint_health = analysis.get("sprint_health", "Unknown")
        completion = analysis.get("completion_percentage", 0)

        print(f"\n🎯 Sprint Status:")
        print(f"  • Health: {sprint_health}")
        print(f"  • Completion: {completion:.1f}%")
        print(f"  • Total items: {analysis.get('total_issues', 0)}")

        # Show file exports
        if "csv_file" in result.data:
            print(f"  • CSV export: {result.data['csv_file']}")
        if "json_file" in result.data:
            print(f"  • JSON export: {result.data['json_file']}")

    except Exception as e:
        print(f"❌ Sprint analysis failed: {e}")

    # Example 3: Quarterly Planning Analysis
    print("\n" + "="*60)
    print("📅 Example 3: HyperFleet Quarterly Planning")
    print("="*60)

    try:
        # Note: You may need to adjust fix versions based on your actual versions
        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="quarterly_planning",
            projects=["HYPERFLEET"],
            fix_versions=["2024.Q4", "v1.0", "Next"],  # Adjust based on your versions
            include_activity_types=True,
            output_format="json"
        )

        print(f"✅ Quarterly analysis completed in {result.execution_time_ms}ms")

        analysis = result.data.get("analysis_results", {})
        by_version = analysis.get("by_fix_version", {})

        print(f"\n📈 Quarterly Progress:")
        for version, data in by_version.items():
            completion = data.get("completion_percentage", 0)
            total = data.get("total", 0)
            done = data.get("done", 0)
            print(f"  • {version}: {done}/{total} items ({completion:.1f}% complete)")

    except Exception as e:
        print(f"❌ Quarterly analysis failed: {e}")

    # Example 4: Security and Vulnerability Tracking
    print("\n" + "="*60)
    print("🔒 Example 4: HyperFleet Security Tracking")
    print("="*60)

    try:
        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="vulnerability_tracking",
            projects=["HYPERFLEET"],
            days=90,  # Look back 3 months
            output_format="csv"
        )

        print(f"✅ Security analysis completed in {result.execution_time_ms}ms")

        analysis = result.data.get("analysis_results", {})
        total_vulns = analysis.get("total_vulnerabilities", 0)
        overdue_pct = analysis.get("overdue_percentage", 0)

        print(f"\n🛡️ Security Posture:")
        print(f"  • Active vulnerabilities: {total_vulns}")
        print(f"  • Overdue items: {overdue_pct:.1f}%")

        priority_dist = analysis.get("priority_distribution", {})
        print(f"  • Priority breakdown:")
        for priority, count in priority_dist.items():
            print(f"    - {priority}: {count}")

    except Exception as e:
        print(f"❌ Security analysis failed: {e}")

    # Example 5: Strategic Work Dashboard
    print("\n" + "="*60)
    print("🎯 Example 5: HyperFleet Strategic Dashboard")
    print("="*60)

    try:
        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="strategic_dashboard",
            projects=["HYPERFLEET"],
            include_activity_types=True,
            output_format="json"
        )

        print(f"✅ Strategic dashboard completed in {result.execution_time_ms}ms")

        analysis = result.data.get("analysis_results", {})
        total_items = analysis.get("total_strategic_items", 0)
        type_dist = analysis.get("type_distribution", {})

        print(f"\n🏗️ Strategic Work Overview:")
        print(f"  • Total strategic items: {total_items}")
        print(f"  • Type breakdown:")
        for work_type, count in type_dist.items():
            print(f"    - {work_type}: {count}")

    except Exception as e:
        print(f"❌ Strategic dashboard failed: {e}")

    # Example 6: Custom Query Analysis
    print("\n" + "="*60)
    print("🔧 Example 6: Custom HyperFleet Query")
    print("="*60)

    try:
        # Custom JQL for HyperFleet-specific analysis
        custom_jql = 'project = HYPERFLEET AND status = "In Progress" AND assignee is not EMPTY'

        result = await manager.execute_skill(
            "jira_export",
            context,
            export_type="custom_query",
            projects=["HYPERFLEET"],  # Still needed for validation
            custom_jql=custom_jql,
            include_capacity_analysis=True,
            output_format="both"
        )

        print(f"✅ Custom query analysis completed in {result.execution_time_ms}ms")
        print(f"📊 Query: {custom_jql}")

        analysis = result.data.get("analysis_results", {})
        total = analysis.get("total_items", 0)
        print(f"\n📈 Custom Analysis Results:")
        print(f"  • Total items found: {total}")

        assignee_breakdown = analysis.get("assignee_breakdown", {})
        print(f"  • Current assignee workload:")
        for assignee, count in sorted(assignee_breakdown.items(), key=lambda x: x[1], reverse=True):
            print(f"    - {assignee}: {count} items")

    except Exception as e:
        print(f"❌ Custom query failed: {e}")

    print("\n" + "="*60)
    print("🎉 HyperFleet JIRA Export Examples Complete!")
    print("="*60)


async def show_hyperfleet_jql_examples():
    """Show HyperFleet-specific JQL query examples."""

    print("\n🔍 HyperFleet JQL Query Examples")
    print("-" * 40)

    jql_examples = {
        "Current work in progress": 'project = HYPERFLEET AND status = "In Progress"',

        "Unassigned critical items": 'project = HYPERFLEET AND priority = Critical AND assignee is EMPTY',

        "Recent bugs": 'project = HYPERFLEET AND issuetype = Bug AND created >= -14d',

        "Overdue items": 'project = HYPERFLEET AND due < now() AND status != Resolved',

        "Items updated this week": 'project = HYPERFLEET AND updated >= -7d',

        "Epics and their progress": 'project = HYPERFLEET AND issuetype = Epic AND status != Closed',

        "Items without fix version": 'project = HYPERFLEET AND fixVersion is EMPTY AND status != Closed',

        "High priority open items": 'project = HYPERFLEET AND priority in (Blocker, Critical, Major) AND status not in (Resolved, Closed)',

        "Recently resolved items": 'project = HYPERFLEET AND status = Resolved AND resolved >= -7d',

        "Items by specific component": 'project = HYPERFLEET AND component = "YOUR_COMPONENT_NAME"',

        "My assigned work": 'project = HYPERFLEET AND assignee = currentUser() AND status != Closed',

        "Work for specific person": 'project = HYPERFLEET AND assignee = "username@redhat.com"'
    }

    for description, jql in jql_examples.items():
        print(f"📝 {description}:")
        print(f"   {jql}")
        print()


async def show_cli_commands():
    """Show CLI commands for HyperFleet JIRA exports."""

    print("\n⚡ CLI Commands for HyperFleet")
    print("-" * 40)

    cli_examples = [
        {
            "description": "Analyze HyperFleet team capacity",
            "command": '''python cli.py execute jira_export \\
  --param export_type="team_capacity" \\
  --param projects='["HYPERFLEET"]' \\
  --param days=30'''
        },
        {
            "description": "Current sprint analysis",
            "command": '''python cli.py execute jira_export \\
  --param export_type="sprint_analysis" \\
  --param projects='["HYPERFLEET"]' \\
  --param output_format="both"'''
        },
        {
            "description": "Security vulnerability tracking",
            "command": '''python cli.py execute jira_export \\
  --param export_type="vulnerability_tracking" \\
  --param projects='["HYPERFLEET"]' \\
  --param days=90'''
        },
        {
            "description": "Custom query for specific team member",
            "command": '''python cli.py execute jira_export \\
  --param export_type="custom_query" \\
  --param projects='["HYPERFLEET"]' \\
  --param custom_jql="project = HYPERFLEET AND assignee = 'your.name@redhat.com'"'''
        }
    ]

    for example in cli_examples:
        print(f"📝 {example['description']}:")
        print(f"```bash")
        print(f"{example['command']}")
        print(f"```")
        print()


if __name__ == "__main__":
    print("🎯 Starting HyperFleet JIRA Export Demonstration...")

    # Run the main demo
    asyncio.run(demonstrate_hyperfleet_jira_exports())

    # Show additional examples
    asyncio.run(show_hyperfleet_jql_examples())
    asyncio.run(show_cli_commands())

    print("\n🎉 Demo complete! Try the CLI commands above with your HyperFleet project.")