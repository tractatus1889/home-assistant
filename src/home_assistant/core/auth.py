"""
OAuth2 authentication handler for Google APIs.

This module manages Google OAuth2 authentication, including token generation,
storage, and automatic refresh.
"""

import pickle
from pathlib import Path
from typing import List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from home_assistant.config.settings import settings
from home_assistant.core.exceptions import (
    AuthenticationError,
    CredentialsNotFoundError,
    TokenExpiredError,
)
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)


class AuthHandler:
    """
    Handles Google OAuth2 authentication flow.

    Manages credential storage, token refresh, and provides authenticated
    credentials to API clients.
    """

    def __init__(
        self,
        scopes: Optional[List[str]] = None,
        token_path: Optional[Path] = None,
        client_secret_path: Optional[Path] = None,
    ):
        """
        Initialize the authentication handler.

        Args:
            scopes: List of OAuth2 scopes to request
            token_path: Path to store/load the token
            client_secret_path: Path to the client secret JSON file
        """
        self.scopes = scopes or settings.all_google_scopes
        self.token_path = token_path or settings.token_path
        self.client_secret_path = client_secret_path or settings.client_secret_path
        self._credentials: Optional[Credentials] = None

    def get_credentials(self) -> Credentials:
        """
        Get valid credentials, refreshing or authenticating as needed.

        Returns:
            Valid Google OAuth2 credentials

        Raises:
            CredentialsNotFoundError: If client_secret.json doesn't exist
            AuthenticationError: If authentication fails
        """
        if self._credentials and self._credentials.valid:
            return self._credentials

        # Try to load existing token
        if self.token_path.exists():
            logger.debug(f"Loading token from {self.token_path}")
            try:
                with open(self.token_path, "rb") as token_file:
                    self._credentials = pickle.load(token_file)
            except Exception as e:
                logger.warning(f"Failed to load token: {e}")
                self._credentials = None

        # Refresh if expired
        if self._credentials and self._credentials.expired and self._credentials.refresh_token:
            logger.info("Token expired, refreshing...")
            try:
                self._credentials.refresh(Request())
                self._save_token()
                logger.info("Token refreshed successfully")
            except Exception as e:
                logger.error(f"Failed to refresh token: {e}")
                raise TokenExpiredError(
                    "Token expired and refresh failed. Please re-authenticate."
                ) from e

        # Authenticate if no valid credentials
        if not self._credentials or not self._credentials.valid:
            self._credentials = self.authenticate()

        return self._credentials

    def authenticate(self) -> Credentials:
        """
        Perform OAuth2 authentication flow.

        Opens a browser window for the user to grant permissions.

        Returns:
            New credentials after successful authentication

        Raises:
            CredentialsNotFoundError: If client_secret.json doesn't exist
            AuthenticationError: If authentication fails
        """
        if not self.client_secret_path.exists():
            raise CredentialsNotFoundError(
                f"Client secret file not found at {self.client_secret_path}. "
                "Please download it from Google Cloud Console and save it to this path."
            )

        logger.info("Starting OAuth2 authentication flow...")
        logger.info(f"Requesting scopes: {', '.join(self.scopes)}")

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.client_secret_path), self.scopes
            )

            # Run local server for OAuth callback
            creds = flow.run_local_server(port=0)

            logger.info("Authentication successful")
            self._credentials = creds
            self._save_token()

            return creds

        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            raise AuthenticationError(f"OAuth2 authentication failed: {e}") from e

    def _save_token(self) -> None:
        """Save credentials to the token file."""
        try:
            # Ensure credentials directory exists
            self.token_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.token_path, "wb") as token_file:
                pickle.dump(self._credentials, token_file)

            logger.debug(f"Token saved to {self.token_path}")
        except Exception as e:
            logger.warning(f"Failed to save token: {e}")

    def refresh_token(self) -> Credentials:
        """
        Force a token refresh.

        Returns:
            Refreshed credentials

        Raises:
            TokenExpiredError: If refresh fails
        """
        if not self._credentials:
            self._credentials = self.get_credentials()

        if not self._credentials.refresh_token:
            raise TokenExpiredError("No refresh token available. Please re-authenticate.")

        try:
            self._credentials.refresh(Request())
            self._save_token()
            logger.info("Token refreshed successfully")
            return self._credentials
        except Exception as e:
            logger.error(f"Failed to refresh token: {e}")
            raise TokenExpiredError(f"Token refresh failed: {e}") from e

    def revoke(self) -> None:
        """Revoke the current credentials and delete the token file."""
        if self.token_path.exists():
            self.token_path.unlink()
            logger.info("Token file deleted")

        self._credentials = None
        logger.info("Credentials revoked")
