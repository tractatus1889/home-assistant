"""
Custom exception hierarchy for the home assistant application.

This module defines all custom exceptions used throughout the application,
providing clear error handling and debugging information.
"""


class HomeAssistantError(Exception):
    """Base exception for all home assistant errors."""

    pass


class ConfigurationError(HomeAssistantError):
    """Raised when there's a configuration problem."""

    pass


class AuthenticationError(HomeAssistantError):
    """Raised when authentication fails."""

    pass


class APIError(HomeAssistantError):
    """Base class for API-related errors."""

    pass


class GmailAPIError(APIError):
    """Raised when Gmail API encounters an error."""

    pass


class CalendarAPIError(APIError):
    """Raised when Calendar API encounters an error."""

    pass


class ClaudeAPIError(APIError):
    """Raised when Claude API encounters an error."""

    pass


class ValidationError(HomeAssistantError):
    """Raised when data validation fails."""

    pass


class CredentialsNotFoundError(AuthenticationError):
    """Raised when OAuth credentials are not found."""

    pass


class TokenExpiredError(AuthenticationError):
    """Raised when the OAuth token has expired and cannot be refreshed."""

    pass
