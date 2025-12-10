#!/usr/bin/env python3
"""
Getting Started with Claude Skills for Engineering Management

This example demonstrates how to use Claude Skills to analyze team performance
and code quality for a Senior Engineering Manager overseeing multiple teams.

Author: Engineering Management Tools Team
Created: 2024-12-09

Usage:
    python examples/getting_started.py

Requirements:
    - Git repositories to analyze
    - Configured integrations (see config documentation)
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime

from core import SkillManager, ExecutionContext, get_settings


async def main():
    """Demonstrate Claude Skills usage for engineering management."""

    print("🚀 Claude Skills for Engineering Management - Getting Started")
    print("=" * 60)

    # Initialize the skill manager
    manager = SkillManager()
    settings = get_settings()

    # Check system status
    print("\n📊 System Status:")
    integration_status = settings.validate_integrations()
    for integration, status in integration_status.items():
        status_emoji = "✅" if status else "❌"
        print(f"  {status_emoji} {integration.title()}")

    if not any(integration_status.values()):
        print("\n⚠️  Warning: No integrations configured. Some skills may not work.")
        print("   See README.md for setup instructions.")

    # List available skills
    print("\n📋 Available Skills:")
    skills = manager.list_skills()
    for skill in skills:
        status_emoji = "✅" if skill["available"] else "❌"
        print(f"  {status_emoji} {skill['name']} - {skill['description'][:50]}...")

    # Create execution context (simulating a Senior Engineering Manager)
    context = ExecutionContext(
        user_id="senior_manager_demo",
        user_role="senior_manager",
        team_ids=["frontend_team", "backend_team", "devops_team"],
        organization_id="demo_org",
        permissions=[
            "read_all_team_metrics",
            "execute_cross_team_analysis",
            "access_strategic_reports",
            "read_codebase",
            "execute_quality_analysis",
            "view_technical_debt_metrics",
            "view_individual_performance",
            "access_git_repositories",
            "view_team_performance"
        ],
        request_id="demo_request_001"
    )

    # Example 1: Team Performance Analysis
    print("\n" + "="*60)
    print("📈 Example 1: Team Performance Analysis")
    print("="*60)

    try:
        # Note: Replace with actual repository paths
        demo_repos = [
            ".",  # Current directory (this project)
            # Add your actual repository paths here
        ]

        print(f"\nAnalyzing team performance for {len(context.team_ids)} teams...")
        print(f"Repository paths: {demo_repos}")

        result = await manager.execute_skill(
            "team_performance",
            context,
            team_ids=context.team_ids,
            repo_paths=demo_repos,
            days=30,
            include_individual_metrics=True,
            include_burnout_analysis=True,
            generate_visualizations=False  # Set to True if you want charts
        )

        print(f"\n✅ Analysis completed in {result.execution_time_ms}ms")

        # Display key insights
        print("\n🔍 Key Insights:")
        for i, insight in enumerate(result.insights, 1):
            print(f"  {i}. {insight}")

        # Display recommendations
        print("\n💡 Recommendations:")
        for i, rec in enumerate(result.recommendations, 1):
            print(f"  {i}. {rec}")

        # Display summary metrics
        if "team_summary" in result.data:
            summary = result.data["team_summary"]
            print(f"\n📊 Summary Metrics:")
            print(f"  • Total commits: {summary.get('total_commits', 0)}")
            print(f"  • Contributors: {summary.get('total_contributors', 0)}")
            print(f"  • Analysis period: {summary.get('analysis_period_days', 0)} days")

    except Exception as e:
        print(f"❌ Team performance analysis failed: {e}")

    # Example 2: Code Quality Assessment
    print("\n" + "="*60)
    print("🔍 Example 2: Code Quality Assessment")
    print("="*60)

    try:
        print("\nAnalyzing code quality for the current project...")

        result = await manager.execute_skill(
            "code_quality",
            context,
            repo_path=".",  # Current directory
            languages=["python"],
            include_tests=True,
            analyze_complexity=True,
            analyze_duplication=True,
            generate_recommendations=True,
            severity_threshold="medium"
        )

        print(f"\n✅ Code quality analysis completed in {result.execution_time_ms}ms")

        # Display quality score
        if "analysis_summary" in result.data:
            summary = result.data["analysis_summary"]
            score = summary.get("overall_quality_score", 0)
            print(f"\n🎯 Overall Quality Score: {score}/100")

            files_analyzed = summary.get("files_analyzed", 0)
            lines_of_code = summary.get("lines_of_code", 0)
            print(f"📁 Files analyzed: {files_analyzed}")
            print(f"📝 Lines of code: {lines_of_code:,}")

        # Display key insights
        print("\n🔍 Key Insights:")
        for i, insight in enumerate(result.insights, 1):
            print(f"  {i}. {insight}")

        # Display recommendations (highlight critical ones)
        print("\n💡 Recommendations:")
        for i, rec in enumerate(result.recommendations, 1):
            if rec.startswith("CRITICAL") or rec.startswith("URGENT"):
                print(f"  🚨 {i}. {rec}")
            else:
                print(f"  {i}. {rec}")

    except Exception as e:
        print(f"❌ Code quality analysis failed: {e}")

    # Example 3: Skill Information and Configuration
    print("\n" + "="*60)
    print("ℹ️  Example 3: Skill Information")
    print("="*60)

    print("\nGetting detailed information about team_performance skill...")
    skill_info = manager.get_skill_info("team_performance")

    if skill_info:
        print(f"📖 Name: {skill_info['name']}")
        print(f"📂 Category: {skill_info['category']}")
        print(f"🔒 Security Level: {skill_info['security_level']}")
        print(f"📋 Description: {skill_info['description']}")
        print(f"🔑 Required Permissions: {', '.join(skill_info['required_permissions'])}")
        print(f"🔌 Required Integrations: {', '.join(skill_info['required_integrations'])}")

        missing_integrations = skill_info.get('integration_status', [])
        if missing_integrations:
            print(f"⚠️  Missing Integrations: {', '.join(missing_integrations)}")
        else:
            print("✅ All integrations configured")

    # Example 4: Execution Statistics
    print("\n" + "="*60)
    print("📊 Example 4: Execution Statistics")
    print("="*60)

    stats = manager.get_execution_stats()
    print(f"📈 Total Executions: {stats['total_executions']}")

    if stats['total_executions'] > 0:
        print(f"✅ Success Rate: {stats['success_rate']:.1f}%")
        print(f"⏱️  Average Execution Time: {stats['average_execution_time_ms']:.0f}ms")
        print(f"🏃 Currently Active: {stats['active_executions']}")

        if stats['skill_usage']:
            print(f"\n📊 Skill Usage:")
            for skill, count in stats['skill_usage'].items():
                print(f"  • {skill}: {count} executions")

    # Save results for further analysis
    print("\n" + "="*60)
    print("💾 Saving Results")
    print("="*60)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"demo_results_{timestamp}.json"

    demo_summary = {
        "timestamp": timestamp,
        "system_status": {
            "integrations": integration_status,
            "execution_stats": stats
        },
        "available_skills": skills,
        "demo_context": context.dict()
    }

    with open(results_file, 'w') as f:
        json.dump(demo_summary, f, indent=2, default=str)

    print(f"📄 Demo results saved to: {results_file}")

    print("\n" + "="*60)
    print("🎉 Demo Complete!")
    print("="*60)
    print("\nNext Steps:")
    print("1. Configure your integrations (Git, Jira, Slack)")
    print("2. Run skills with your actual repository data")
    print("3. Set up automated reporting for your teams")
    print("4. Customize skills for your specific needs")
    print("\nFor more information, see docs/user_guide.md")


if __name__ == "__main__":
    # Run the demo
    asyncio.run(main())