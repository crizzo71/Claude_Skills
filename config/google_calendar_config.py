"""
Google Calendar Integration Configuration

Handles OAuth setup, credential management, and API configuration
for Google Calendar integration in the Calendar Analytics skill.

Author: Engineering Management Tools Team
Created: 2024-12-10
Security Level: HIGH - Handles OAuth credentials

Security Notes:
- Never store client secrets in source code
- Use environment variables for sensitive configuration
- Implement proper token refresh logic
- Encrypt stored credentials at rest
"""

import os
from typing import Dict, Any, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import json
import logging

logger = logging.getLogger(__name__)


class GoogleCalendarConfig:
    """Configuration manager for Google Calendar API integration."""

    # OAuth 2.0 scopes for Calendar API
    CALENDAR_SCOPES = [
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/calendar.events.readonly'
    ]

    def __init__(self):
        self.client_config = self._load_client_config()
        self.credentials_store_path = self._get_credentials_path()

    def _load_client_config(self) -> Dict[str, Any]:
        """Load OAuth client configuration from environment or file."""

        # Method 1: From environment variables (recommended for production)
        client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
        client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')

        if client_id and client_secret:
            return {
                "web": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost:8080/oauth/callback"]
                }
            }

        # Method 2: From credentials file (for development)
        credentials_file = os.getenv('GOOGLE_CALENDAR_CREDENTIALS_FILE', 'config/google_credentials.json')

        try:
            with open(credentials_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Google Calendar credentials file not found: {credentials_file}")
            return self._get_example_config()

    def _get_example_config(self) -> Dict[str, Any]:
        """Return example configuration structure."""
        return {
            "web": {
                "client_id": "YOUR_CLIENT_ID.apps.googleusercontent.com",
                "client_secret": "YOUR_CLIENT_SECRET",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost:8080/oauth/callback"]
            }
        }

    def _get_credentials_path(self) -> str:
        """Get path for storing user credentials."""
        credentials_dir = os.path.expanduser('~/.claude_skills')
        os.makedirs(credentials_dir, exist_ok=True)
        return os.path.join(credentials_dir, 'calendar_credentials.json')

    def get_oauth_flow(self) -> Flow:
        """Create OAuth flow for user authentication."""
        try:
            flow = Flow.from_client_config(
                self.client_config,
                scopes=self.CALENDAR_SCOPES,
                redirect_uri='http://localhost:8080/oauth/callback'
            )
            return flow
        except Exception as e:
            logger.error(f"Failed to create OAuth flow: {e}")
            raise

    def load_user_credentials(self, user_id: str) -> Optional[Credentials]:
        """Load stored credentials for a user."""
        try:
            credentials_file = f"{self.credentials_store_path}.{user_id}"

            if not os.path.exists(credentials_file):
                return None

            with open(credentials_file, 'r') as f:
                creds_data = json.load(f)

            credentials = Credentials.from_authorized_user_info(creds_data, self.CALENDAR_SCOPES)

            # Refresh token if needed
            if credentials.expired and credentials.refresh_token:
                try:
                    credentials.refresh(Request())
                    self.save_user_credentials(user_id, credentials)
                except Exception as e:
                    logger.warning(f"Failed to refresh credentials for user {user_id}: {e}")
                    return None

            return credentials

        except Exception as e:
            logger.error(f"Failed to load credentials for user {user_id}: {e}")
            return None

    def save_user_credentials(self, user_id: str, credentials: Credentials) -> bool:
        """Save user credentials securely."""
        try:
            credentials_file = f"{self.credentials_store_path}.{user_id}"

            creds_data = {
                'token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'token_uri': credentials.token_uri,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'scopes': credentials.scopes
            }

            # Write with restricted permissions
            with open(credentials_file, 'w') as f:
                json.dump(creds_data, f)

            # Set file permissions (owner only)
            os.chmod(credentials_file, 0o600)

            logger.info(f"Saved credentials for user {user_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to save credentials for user {user_id}: {e}")
            return False

    def get_calendar_service(self, user_id: str):
        """Get authenticated Google Calendar service for user."""
        credentials = self.load_user_credentials(user_id)

        if not credentials:
            raise ValueError(f"No valid credentials found for user {user_id}. Please authenticate first.")

        try:
            service = build('calendar', 'v3', credentials=credentials)
            return service
        except Exception as e:
            logger.error(f"Failed to build Calendar service for user {user_id}: {e}")
            raise

    def revoke_user_credentials(self, user_id: str) -> bool:
        """Revoke and delete user credentials."""
        try:
            credentials = self.load_user_credentials(user_id)

            if credentials:
                # Revoke the token
                credentials.revoke(Request())

            # Delete credentials file
            credentials_file = f"{self.credentials_store_path}.{user_id}"
            if os.path.exists(credentials_file):
                os.remove(credentials_file)

            logger.info(f"Revoked credentials for user {user_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to revoke credentials for user {user_id}: {e}")
            return False

    def test_connection(self, user_id: str) -> bool:
        """Test if the calendar connection is working."""
        try:
            service = self.get_calendar_service(user_id)

            # Simple test - get calendar list
            calendar_list = service.calendarList().list().execute()

            logger.info(f"Calendar connection test successful for user {user_id}")
            return True

        except Exception as e:
            logger.warning(f"Calendar connection test failed for user {user_id}: {e}")
            return False

    def setup_instructions(self) -> str:
        """Return setup instructions for Google Calendar integration."""
        return """
Google Calendar Integration Setup:

1. Create Google Cloud Project:
   - Go to https://console.cloud.google.com/
   - Create a new project or select existing one
   - Enable the Google Calendar API

2. Create OAuth 2.0 Credentials:
   - Go to APIs & Credentials > Credentials
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - Application type: "Web application"
   - Add authorized redirect URI: http://localhost:8080/oauth/callback

3. Configure Credentials:
   Method A - Environment Variables (Recommended):
   export GOOGLE_CALENDAR_CLIENT_ID="your-client-id"
   export GOOGLE_CALENDAR_CLIENT_SECRET="your-client-secret"

   Method B - Credentials File:
   Create config/google_credentials.json with your OAuth client configuration

4. First Time Authentication:
   - Run the calendar skill
   - It will open a browser for OAuth authentication
   - Grant calendar read permissions
   - Credentials will be saved for future use

Security Notes:
- Never commit credentials files to version control
- Store credentials securely with appropriate file permissions
- Consider using Google Cloud Secret Manager for production deployments
"""


# Singleton instance
calendar_config = GoogleCalendarConfig()