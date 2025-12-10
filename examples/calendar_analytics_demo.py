"""
Calendar Analytics Demo

Demonstrates the calendar analytics skill with sample usage and authentication setup.

Author: Engineering Management Tools Team
Created: 2024-12-10
"""

import asyncio
import sys
import os

# Add the parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.calendar_analytics import CalendarAnalytics
from core.skill_base import ExecutionContext, SkillCategory, SecurityLevel
from config.google_calendar_config import calendar_config
import logging


def setup_logging():
    """Setup logging for demo."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


async def setup_authentication(user_id: str):
    """Setup Google Calendar authentication for the user."""
    print("Setting up Google Calendar authentication...")
    print(calendar_config.setup_instructions())

    # Check if user already has credentials
    if calendar_config.test_connection(user_id):
        print(f"✅ Authentication already setup for user {user_id}")
        return True

    print(f"❌ No valid credentials found for user {user_id}")
    print("Please set up your Google Calendar credentials as described above.")
    return False


async def run_calendar_analysis_demo():
    """Run a comprehensive calendar analysis demo."""
    setup_logging()

    print("🗓️  Calendar Analytics Skill Demo")
    print("=" * 50)

    # Create skill instance
    calendar_skill = CalendarAnalytics(
        name="calendar_analytics",
        category=SkillCategory.CALENDAR_ANALYTICS,
        security_level=SecurityLevel.CONFIDENTIAL
    )

    # Create execution context
    context = ExecutionContext(
        user_id="demo_user_123",
        user_role="manager",
        team_ids=["team_1"],
        organization_id="demo_org",
        permissions=["read_calendar_data", "access_personal_analytics"],
        request_id="demo_request_001"
    )

    try:
        # Setup authentication
        auth_success = await setup_authentication(context.user_id)
        if not auth_success:
            print("\n📝 Running with mock data for demonstration...")

        # Run calendar analysis with different configurations
        print("\n📊 Running Weekly Calendar Analysis...")
        print("-" * 40)

        # Example 1: Basic weekly analysis
        print("\n1️⃣  Basic Weekly Analysis (Last 1 week)")
        result1 = await calendar_skill.execute_safe(
            context=context,
            weeks_back=1,
            generate_visualizations=True
        )

        if result1.success:
            print("✅ Analysis completed successfully!")
            print_analysis_summary(result1)
        else:
            print("❌ Analysis failed")

        # Example 2: Extended analysis with custom business hours
        print("\n2️⃣  Extended Analysis (Last 2 weeks, Custom hours 8-18)")
        result2 = await calendar_skill.execute_safe(
            context=context,
            weeks_back=2,
            business_start_hour=8,
            business_end_hour=18,
            include_declined_events=False
        )

        if result2.success:
            print("✅ Extended analysis completed!")
            print_analysis_summary(result2)

        # Example 3: Focus time analysis
        print("\n3️⃣  Focus Time Analysis")
        result3 = await calendar_skill.execute_safe(
            context=context,
            weeks_back=1,
            analyze_focus_time=True,
            categorize_meetings=True
        )

        if result3.success:
            print("✅ Focus time analysis completed!")
            print_focus_analysis(result3)

        print("\n🎉 Demo completed successfully!")

    except Exception as e:
        print(f"❌ Demo failed: {str(e)}")
        logging.error(f"Demo error: {e}", exc_info=True)


def print_analysis_summary(result):
    """Print a formatted summary of the analysis results."""
    data = result.data

    print(f"\n📈 Analysis Summary:")
    summary = data.get("analysis_summary", {})
    print(f"   • Weeks analyzed: {summary.get('weeks_analyzed', 'N/A')}")
    print(f"   • Total events: {summary.get('total_events', 'N/A')}")
    print(f"   • Business hours: {summary.get('business_hours', 'N/A')}")

    # Meeting metrics
    meeting_metrics = data.get("meeting_metrics", {})
    if meeting_metrics:
        print(f"\n📅 Meeting Metrics:")
        print(f"   • Total meetings: {meeting_metrics.get('total_meetings', 0)}")
        print(f"   • Total meeting time: {meeting_metrics.get('total_meeting_time_hours', 0)} hours")
        print(f"   • Average meeting length: {meeting_metrics.get('average_meeting_length_minutes', 0)} minutes")

    # Work-life balance
    balance_metrics = data.get("balance_metrics", {})
    if balance_metrics:
        print(f"\n⚖️  Work-Life Balance:")
        print(f"   • Balance score: {balance_metrics.get('work_life_balance_score', 0)}/10")
        print(f"   • Weekend meetings: {balance_metrics.get('weekend_meetings', 0)}")
        print(f"   • After hours meetings: {balance_metrics.get('after_hours_meetings', 0)}")

    # Insights
    if result.insights:
        print(f"\n💡 Key Insights:")
        for insight in result.insights:
            print(f"   • {insight}")

    # Recommendations
    if result.recommendations:
        print(f"\n🎯 Recommendations:")
        for rec in result.recommendations:
            print(f"   • {rec}")


def print_focus_analysis(result):
    """Print focus time analysis results."""
    focus_metrics = result.data.get("focus_metrics", {})

    if focus_metrics:
        print(f"\n🎯 Focus Time Analysis:")
        print(f"   • Total focus time: {focus_metrics.get('total_focus_time_hours', 0)} hours")
        print(f"   • Average daily focus: {focus_metrics.get('avg_daily_focus_hours', 0)} hours")
        print(f"   • Focus time percentage: {focus_metrics.get('focus_time_percentage', 0)}%")
        print(f"   • Largest focus block: {focus_metrics.get('largest_focus_block_hours', 0)} hours")

    # Meeting categories
    meeting_metrics = result.data.get("meeting_metrics", {})
    categories = meeting_metrics.get("meeting_categories", {})

    if categories:
        print(f"\n📝 Meeting Categories:")
        for category, stats in categories.items():
            if stats.get("count", 0) > 0:
                category_name = category.replace("_", " ").title()
                print(f"   • {category_name}: {stats['count']} meetings ({stats['total_time_minutes']} min)")


def print_authentication_guide():
    """Print authentication setup guide."""
    print("""
🔐 Google Calendar Authentication Setup

To use real calendar data instead of mock data:

1. Go to Google Cloud Console (https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Calendar API
4. Create OAuth 2.0 credentials (Web application)
5. Add redirect URI: http://localhost:8080/oauth/callback
6. Download the credentials JSON file

7. Set up credentials:
   Option A: Environment variables (recommended)
   export GOOGLE_CALENDAR_CLIENT_ID="your-client-id"
   export GOOGLE_CALENDAR_CLIENT_SECRET="your-client-secret"

   Option B: Credentials file
   cp config/google_credentials.json.example config/google_credentials.json
   # Edit the file with your actual credentials

8. Run the demo again - it will guide you through OAuth authentication
""")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--auth-guide":
        print_authentication_guide()
    else:
        asyncio.run(run_calendar_analysis_demo())