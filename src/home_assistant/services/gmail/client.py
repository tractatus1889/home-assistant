"""
Gmail API client wrapper.

This module provides a clean interface to the Gmail API, handling authentication,
error handling, and data transformation.
"""

import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import List, Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from home_assistant.core.auth import AuthHandler
from home_assistant.core.exceptions import GmailAPIError
from home_assistant.services.gmail.models import Email, EmailFilter, Label
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)


class GmailClient:
    """
    Client for interacting with Gmail API.

    Provides methods for reading, sending, and managing emails.
    """

    def __init__(self, auth_handler: AuthHandler):
        """
        Initialize Gmail client.

        Args:
            auth_handler: Authenticated handler for Google OAuth2
        """
        self.auth_handler = auth_handler
        self._service = None

    @property
    def service(self):
        """Get or create Gmail API service instance."""
        if self._service is None:
            creds = self.auth_handler.get_credentials()
            self._service = build("gmail", "v1", credentials=creds)
        return self._service

    def list_messages(
        self,
        filter: Optional[EmailFilter] = None,
        max_results: int = 100,
        include_spam_trash: bool = False,
    ) -> List[Email]:
        """
        List emails matching the filter criteria.

        Args:
            filter: Filter criteria for emails
            max_results: Maximum number of emails to return
            include_spam_trash: Whether to include spam and trash

        Returns:
            List of Email objects

        Raises:
            GmailAPIError: If API request fails
        """
        try:
            query = filter.to_gmail_query() if filter else ""
            logger.debug(f"Listing messages with query: {query}")

            # Get message IDs
            response = (
                self.service.users()
                .messages()
                .list(
                    userId="me",
                    q=query,
                    maxResults=max_results,
                    includeSpamTrash=include_spam_trash,
                )
                .execute()
            )

            messages = response.get("messages", [])
            logger.info(f"Found {len(messages)} messages")

            # Fetch full message details
            emails = []
            for msg in messages:
                try:
                    email = self.get_message(msg["id"])
                    emails.append(email)
                except Exception as e:
                    logger.warning(f"Failed to fetch message {msg['id']}: {e}")

            return emails

        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            raise GmailAPIError(f"Failed to list messages: {e}") from e

    def get_message(self, message_id: str) -> Email:
        """
        Get a specific email by ID.

        Args:
            message_id: Gmail message ID

        Returns:
            Email object

        Raises:
            GmailAPIError: If API request fails
        """
        try:
            logger.debug(f"Fetching message: {message_id}")

            message = (
                self.service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )

            return Email.from_gmail_message(message)

        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            raise GmailAPIError(f"Failed to get message {message_id}: {e}") from e

    def send_message(
        self,
        to: str,
        subject: str,
        body: str,
        body_html: Optional[str] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        attachments: Optional[List[Path]] = None,
    ) -> Email:
        """
        Send an email.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            body_html: HTML body (optional)
            cc: CC recipients
            bcc: BCC recipients
            attachments: List of file paths to attach

        Returns:
            Sent Email object

        Raises:
            GmailAPIError: If sending fails
        """
        try:
            logger.info(f"Sending email to {to}")

            # Create message
            if body_html or attachments:
                message = MIMEMultipart()
                message.attach(MIMEText(body, "plain"))
                if body_html:
                    message.attach(MIMEText(body_html, "html"))
            else:
                message = MIMEText(body)

            message["to"] = to
            message["subject"] = subject

            if cc:
                message["cc"] = ", ".join(cc)
            if bcc:
                message["bcc"] = ", ".join(bcc)

            # Add attachments
            if attachments:
                for file_path in attachments:
                    self._attach_file(message, file_path)

            # Encode and send
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

            sent_message = (
                self.service.users()
                .messages()
                .send(userId="me", body={"raw": raw_message})
                .execute()
            )

            logger.info(f"Email sent successfully: {sent_message['id']}")
            return self.get_message(sent_message["id"])

        except HttpError as e:
            logger.error(f"Failed to send email: {e}")
            raise GmailAPIError(f"Failed to send email: {e}") from e

    def modify_labels(
        self,
        message_id: str,
        add_labels: Optional[List[str]] = None,
        remove_labels: Optional[List[str]] = None,
    ) -> Email:
        """
        Add or remove labels from an email.

        Args:
            message_id: Gmail message ID
            add_labels: Labels to add
            remove_labels: Labels to remove

        Returns:
            Updated Email object

        Raises:
            GmailAPIError: If modification fails
        """
        try:
            body = {}
            if add_labels:
                body["addLabelIds"] = add_labels
            if remove_labels:
                body["removeLabelIds"] = remove_labels

            logger.debug(f"Modifying labels for {message_id}: {body}")

            self.service.users().messages().modify(
                userId="me", id=message_id, body=body
            ).execute()

            return self.get_message(message_id)

        except HttpError as e:
            logger.error(f"Failed to modify labels: {e}")
            raise GmailAPIError(f"Failed to modify labels: {e}") from e

    def trash_message(self, message_id: str) -> None:
        """
        Move an email to trash.

        Args:
            message_id: Gmail message ID

        Raises:
            GmailAPIError: If operation fails
        """
        try:
            logger.info(f"Trashing message: {message_id}")

            self.service.users().messages().trash(userId="me", id=message_id).execute()

        except HttpError as e:
            logger.error(f"Failed to trash message: {e}")
            raise GmailAPIError(f"Failed to trash message: {e}") from e

    def delete_message(self, message_id: str) -> None:
        """
        Permanently delete an email.

        Args:
            message_id: Gmail message ID

        Raises:
            GmailAPIError: If operation fails
        """
        try:
            logger.warning(f"Permanently deleting message: {message_id}")

            self.service.users().messages().delete(userId="me", id=message_id).execute()

        except HttpError as e:
            logger.error(f"Failed to delete message: {e}")
            raise GmailAPIError(f"Failed to delete message: {e}") from e

    def mark_as_read(self, message_id: str) -> Email:
        """
        Mark an email as read.

        Args:
            message_id: Gmail message ID

        Returns:
            Updated Email object
        """
        return self.modify_labels(message_id, remove_labels=["UNREAD"])

    def mark_as_unread(self, message_id: str) -> Email:
        """
        Mark an email as unread.

        Args:
            message_id: Gmail message ID

        Returns:
            Updated Email object
        """
        return self.modify_labels(message_id, add_labels=["UNREAD"])

    def star(self, message_id: str) -> Email:
        """
        Star an email.

        Args:
            message_id: Gmail message ID

        Returns:
            Updated Email object
        """
        return self.modify_labels(message_id, add_labels=["STARRED"])

    def unstar(self, message_id: str) -> Email:
        """
        Remove star from an email.

        Args:
            message_id: Gmail message ID

        Returns:
            Updated Email object
        """
        return self.modify_labels(message_id, remove_labels=["STARRED"])

    def list_labels(self) -> List[Label]:
        """
        List all Gmail labels.

        Returns:
            List of Label objects

        Raises:
            GmailAPIError: If API request fails
        """
        try:
            response = self.service.users().labels().list(userId="me").execute()

            labels = [Label(**label) for label in response.get("labels", [])]
            logger.debug(f"Found {len(labels)} labels")

            return labels

        except HttpError as e:
            logger.error(f"Failed to list labels: {e}")
            raise GmailAPIError(f"Failed to list labels: {e}") from e

    def _attach_file(self, message: MIMEMultipart, file_path: Path) -> None:
        """
        Attach a file to a MIME message.

        Args:
            message: MIME message to attach to
            file_path: Path to file to attach
        """
        with open(file_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())

        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename= {file_path.name}",
        )

        message.attach(part)
        logger.debug(f"Attached file: {file_path.name}")
