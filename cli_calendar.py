#!/usr/bin/env python3
"""
Calendar Analytics CLI

Command-line interface for the Calendar Analytics skill.
Provides easy access to weekly calendar analysis and insights.

Usage:
    python cli_calendar.py analyze [options]
    python cli_calendar.py auth
    python cli_calendar.py test

Author: Engineering Management Tools Team
Created: 2024-12-10
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime
import json

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from skills.calendar_analytics import CalendarAnalytics
from core.skill_base import ExecutionContext, SkillCategory, SecurityLevel
from config.google_calendar_config import calendar_config
import logging


def setup_logging(verbose: bool = False):
    """Setup logging for CLI."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )


def create_execution_context(user_id: str = None) -> ExecutionContext:
    """Create execution context for CLI usage."""
    if not user_id:
        user_id = os.getenv('USER', 'cli_user')

    return ExecutionContext(
        user_id=user_id,
        user_role="manager",
        team_ids=["cli_team"],
        organization_id="cli_org",
        permissions=["read_calendar_data", "access_personal_analytics"],
        request_id=f"cli_request_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    )


async def cmd_analyze(args):
    """Run calendar analysis."""
    print("🗓️  Calendar Analytics")
    print("=" * 30)

    # Create skill instance
    calendar_skill = CalendarAnalytics(
        name="calendar_analytics",
        category=SkillCategory.CALENDAR_ANALYTICS,
        security_level=SecurityLevel.CONFIDENTIAL
    )

    # Create execution context
    context = create_execution_context(args.user_id)

    try:
        # Prepare parameters
        params = {
            "weeks_back": args.weeks,
            "business_start_hour": args.start_hour,
            "business_end_hour": args.end_hour,
            "include_declined_events": args.include_declined,
            "categorize_meetings": args.categorize,
            "analyze_focus_time": args.focus_time,
            "generate_visualizations": args.visualizations
        }

        if args.calendar_id:
            params["calendar_id"] = args.calendar_id

        print(f"📊 Analyzing {args.weeks} week{'s' if args.weeks > 1 else ''} of calendar data...")

        # Run analysis
        result = await calendar_skill.execute_safe(context=context, **params)

        if result.success:
            print("✅ Analysis completed successfully!\n")
            print_detailed_results(result, args.output_format)

            # Save results to file if requested
            if args.output:
                save_results(result, args.output, args.output_format)
                print(f"💾 Results saved to: {args.output}")

        else:
            print("❌ Analysis failed")
            return 1

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        if args.verbose:
            logging.exception("CLI error")
        return 1

    return 0


def cmd_auth(args):
    """Setup authentication."""
    print("🔐 Google Calendar Authentication Setup")
    print("=" * 40)

    context = create_execution_context(args.user_id)

    # Test existing connection
    if calendar_config.test_connection(context.user_id):
        print(f"✅ User {context.user_id} is already authenticated")
        return 0

    # Show setup instructions
    print(calendar_config.setup_instructions())

    # TODO: Implement OAuth flow for CLI
    print("\n⚠️  OAuth flow not yet implemented for CLI")
    print("Please follow the setup instructions above and try again.")

    return 1


def cmd_test(args):
    """Test calendar connection."""
    print("🧪 Testing Calendar Connection")
    print("=" * 30)

    context = create_execution_context(args.user_id)

    if calendar_config.test_connection(context.user_id):
        print(f"✅ Connection successful for user {context.user_id}")
        return 0
    else:
        print(f"❌ Connection failed for user {context.user_id}")
        print("Run 'python cli_calendar.py auth' to setup authentication")
        return 1


def print_detailed_results(result, output_format: str):
    """Print detailed analysis results."""
    data = result.data

    # Analysis summary
    summary = data.get("analysis_summary", {})
    print("📈 ANALYSIS SUMMARY")
    print(f"   Weeks analyzed: {summary.get('weeks_analyzed', 'N/A')}")
    print(f"   Total events: {summary.get('total_events', 'N/A')}")
    print(f"   Analysis period: {summary.get('analysis_period', 'N/A')}")
    print(f"   Business hours: {summary.get('business_hours', 'N/A')}\n")

    # Meeting metrics
    meeting_metrics = data.get("meeting_metrics", {})
    if meeting_metrics:
        print("📅 MEETING METRICS")
        print(f"   Total meetings: {meeting_metrics.get('total_meetings', 0)}")
        print(f"   Total time: {meeting_metrics.get('total_meeting_time_hours', 0)} hours")
        print(f"   Average length: {meeting_metrics.get('average_meeting_length_minutes', 0)} minutes")
        print(f"   Longest meeting: {meeting_metrics.get('longest_meeting_minutes', 0)} minutes")
        print(f"   Shortest meeting: {meeting_metrics.get('shortest_meeting_minutes', 0)} minutes\n")

        # Meeting categories
        categories = meeting_metrics.get("meeting_categories", {})
        if categories:
            print("📝 MEETING CATEGORIES")
            for category, stats in categories.items():
                if stats.get("count", 0) > 0:
                    category_name = category.replace("_", " ").title()
                    print(f"   {category_name}: {stats['count']} meetings ({stats['total_time_minutes']} min)")
            print()

    # Focus time analysis
    focus_metrics = data.get("focus_metrics", {})
    if focus_metrics:
        print("🎯 FOCUS TIME ANALYSIS")
        print(f"   Total focus time: {focus_metrics.get('total_focus_time_hours', 0)} hours")
        print(f"   Daily average: {focus_metrics.get('avg_daily_focus_hours', 0)} hours")
        print(f"   Focus percentage: {focus_metrics.get('focus_time_percentage', 0)}%")
        print(f"   Largest block: {focus_metrics.get('largest_focus_block_hours', 0)} hours")
        print(f"   Total blocks: {focus_metrics.get('total_focus_blocks', 0)}")
        print(f"   Average block: {focus_metrics.get('avg_focus_block_hours', 0)} hours\n")

    # Productivity patterns
    productivity_metrics = data.get("productivity_metrics", {})
    if productivity_metrics:
        print("📊 PRODUCTIVITY PATTERNS")
        print(f"   Meeting density: {productivity_metrics.get('meeting_density', 'N/A')}")
        print(f"   Fragmentation score: {productivity_metrics.get('fragmentation_score', 0)}")

        peak_hours = productivity_metrics.get("peak_meeting_hours", [])
        if peak_hours:
            peak_hours_str = ", ".join([f"{h:02d}:00" for h in peak_hours])
            print(f"   Peak meeting hours: {peak_hours_str}")
        print()

    # Work-life balance
    balance_metrics = data.get("balance_metrics", {})
    if balance_metrics:
        print("⚖️  WORK-LIFE BALANCE")
        print(f"   Balance score: {balance_metrics.get('work_life_balance_score', 0)}/10")
        print(f"   Balance status: {balance_metrics.get('balance_status', 'unknown')}")
        print(f"   Weekend meetings: {balance_metrics.get('weekend_meetings', 0)}")
        print(f"   After-hours meetings: {balance_metrics.get('after_hours_meetings', 0)}")
        print(f"   Early meetings: {balance_metrics.get('early_meetings', 0)}\n")

    # Insights
    if result.insights:
        print("💡 KEY INSIGHTS")
        for i, insight in enumerate(result.insights, 1):
            print(f"   {i}. {insight}")
        print()

    # Recommendations
    if result.recommendations:
        print("🎯 RECOMMENDATIONS")
        for i, rec in enumerate(result.recommendations, 1):
            print(f"   {i}. {rec}")
        print()


def save_results(result, output_path: str, format_type: str):
    """Save results to file."""
    if format_type.lower() == 'json':
        # Convert result to dict and save as JSON
        result_dict = {
            "skill_name": result.skill_name,
            "success": result.success,
            "timestamp": result.timestamp.isoformat(),
            "data": result.data,
            "insights": result.insights,
            "recommendations": result.recommendations,
            "metadata": result.metadata
        }

        with open(output_path, 'w') as f:
            json.dump(result_dict, f, indent=2)

    else:  # text format
        with open(output_path, 'w') as f:
            f.write("CALENDAR ANALYTICS RESULTS\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Generated: {result.timestamp}\n")
            f.write(f"Analysis Period: {result.data.get('analysis_summary', {}).get('analysis_period', 'N/A')}\n\n")

            # Write insights
            if result.insights:
                f.write("INSIGHTS:\n")
                for insight in result.insights:
                    f.write(f"• {insight}\n")
                f.write("\n")

            # Write recommendations
            if result.recommendations:
                f.write("RECOMMENDATIONS:\n")
                for rec in result.recommendations:
                    f.write(f"• {rec}\n")
                f.write("\n")

            # Write detailed data as JSON
            f.write("DETAILED DATA:\n")
            json.dump(result.data, f, indent=2)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Calendar Analytics CLI - Analyze your weekly calendar patterns",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli_calendar.py analyze                    # Analyze last week
  python cli_calendar.py analyze --weeks 2          # Analyze last 2 weeks
  python cli_calendar.py analyze --start-hour 8 --end-hour 18  # Custom business hours
  python cli_calendar.py analyze --output results.json --format json  # Save as JSON
  python cli_calendar.py auth                       # Setup authentication
  python cli_calendar.py test                       # Test connection
        """
    )

    # Add global options
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--user-id", help="User ID for authentication (default: $USER)")

    # Add subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze calendar data")
    analyze_parser.add_argument("--weeks", type=int, default=1, help="Number of weeks to analyze (1-12)")
    analyze_parser.add_argument("--calendar-id", help="Calendar ID (default: primary)")
    analyze_parser.add_argument("--start-hour", type=int, default=9, help="Business start hour (0-23)")
    analyze_parser.add_argument("--end-hour", type=int, default=17, help="Business end hour (0-23)")
    analyze_parser.add_argument("--include-declined", action="store_true", help="Include declined events")
    analyze_parser.add_argument("--no-categorize", dest="categorize", action="store_false", help="Skip meeting categorization")
    analyze_parser.add_argument("--no-focus", dest="focus_time", action="store_false", help="Skip focus time analysis")
    analyze_parser.add_argument("--no-viz", dest="visualizations", action="store_false", help="Skip visualizations")
    analyze_parser.add_argument("--output", "-o", help="Output file path")
    analyze_parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    analyze_parser.set_defaults(func=cmd_analyze)

    # Auth command
    auth_parser = subparsers.add_parser("auth", help="Setup Google Calendar authentication")
    auth_parser.set_defaults(func=cmd_auth)

    # Test command
    test_parser = subparsers.add_parser("test", help="Test calendar connection")
    test_parser.set_defaults(func=cmd_test)

    # Parse arguments
    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)

    # Show help if no command specified
    if not args.command:
        parser.print_help()
        return 1

    # Run the appropriate command
    try:
        if asyncio.iscoroutinefunction(args.func):
            return asyncio.run(args.func(args))
        else:
            return args.func(args)
    except KeyboardInterrupt:
        print("\n❌ Cancelled by user")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if args.verbose:
            logging.exception("CLI error")
        return 1


if __name__ == "__main__":
    sys.exit(main())