"""
Pytest configuration and shared fixtures.

This module provides common fixtures used across all tests, including
mocked credentials, API clients, and test data.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock
from google.oauth2.credentials import Credentials

from config.settings import Settings


@pytest.fixture
def test_settings(tmp_path):
    """Provide test settings with temporary directories."""
    return Settings(
        CONFIG_DIR=tmp_path / ".home_assistant",
        CREDENTIALS_DIR=tmp_path / ".home_assistant" / "credentials",
        CLAUDE_API_KEY="test-api-key",
        LOG_LEVEL="DEBUG",
    )


@pytest.fixture
def mock_credentials():
    """Provide mock Google OAuth2 credentials."""
    creds = Mock(spec=Credentials)
    creds.valid = True
    creds.expired = False
    creds.refresh_token = "mock_refresh_token"
    return creds


@pytest.fixture
def mock_auth_handler(mock_credentials):
    """Provide a mock AuthHandler."""
    from home_assistant.core.auth import AuthHandler

    handler = Mock(spec=AuthHandler)
    handler.get_credentials.return_value = mock_credentials
    handler.authenticate.return_value = mock_credentials
    return handler


@pytest.fixture
def mock_gmail_service():
    """Provide a mock Gmail API service."""
    service = MagicMock()
    return service


@pytest.fixture
def mock_calendar_service():
    """Provide a mock Calendar API service."""
    service = MagicMock()
    return service


@pytest.fixture
def mock_anthropic_client():
    """Provide a mock Anthropic (Claude) client."""
    from anthropic import Anthropic

    client = Mock(spec=Anthropic)
    return client


@pytest.fixture
def sample_email_data():
    """Provide sample email data for testing."""
    return {
        "id": "test_email_1",
        "threadId": "thread_1",
        "labelIds": ["INBOX", "UNREAD"],
        "snippet": "This is a test email",
        "payload": {
            "headers": [
                {"name": "From", "value": "sender@example.com"},
                {"name": "To", "value": "receiver@example.com"},
                {"name": "Subject", "value": "Test Email Subject"},
                {"name": "Date", "value": "Mon, 1 Jan 2024 10:00:00 +0000"},
            ],
            "body": {"data": "VGhpcyBpcyBhIHRlc3QgZW1haWwgYm9keQ=="},  # base64 encoded
        },
    }


@pytest.fixture
def sample_calendar_event():
    """Provide sample calendar event data for testing."""
    return {
        "id": "event_1",
        "summary": "Test Event",
        "description": "This is a test event",
        "start": {
            "dateTime": "2024-01-15T10:00:00-07:00",
            "timeZone": "America/Los_Angeles",
        },
        "end": {
            "dateTime": "2024-01-15T11:00:00-07:00",
            "timeZone": "America/Los_Angeles",
        },
        "attendees": [
            {"email": "attendee1@example.com"},
            {"email": "attendee2@example.com"},
        ],
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email", "minutes": 60},
                {"method": "popup", "minutes": 10},
            ],
        },
    }


@pytest.fixture
def sample_tracking_response():
    """Provide sample Claude API response for tracking info extraction."""
    return {
        "tracking_number": "1Z999AA10123456784",
        "carrier": "UPS",
        "estimated_delivery": "2024-01-05",
        "status": "In transit",
    }


@pytest.fixture
def sample_billing_response():
    """Provide sample Claude API response for billing info extraction."""
    return {
        "vendor": "AWS",
        "amount": "$127.43",
        "due_date": "2024-01-15",
        "invoice_number": "123-456789",
        "description": "Amazon Web Services monthly charge",
    }
