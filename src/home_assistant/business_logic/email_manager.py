"""
High-level email management business logic.

This module provides business logic for email operations, integrating
Gmail API and Claude AI for intelligent email processing.
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any

from home_assistant.services.gmail.client import GmailClient
from home_assistant.services.gmail.models import Email, EmailFilter
from home_assistant.services.claude.client import ClaudeClient
from home_assistant.services.claude.extractors import (
    TrackingInfo,
    BillingInfo,
    MeetingInfo,
    ActionItems,
    EmailSummary,
    FlightInfo,
    HotelInfo,
)
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)


class EmailManager:
    """
    High-level manager for email operations.

    Combines Gmail API access with Claude AI for intelligent email processing.
    """

    def __init__(
        self,
        gmail_client: GmailClient,
        claude_client: Optional[ClaudeClient] = None,
    ):
        """
        Initialize email manager.

        Args:
            gmail_client: Gmail API client
            claude_client: Claude AI client (optional, required for AI features)
        """
        self.gmail = gmail_client
        self.claude = claude_client

        logger.info("EmailManager initialized")

    def get_unread_emails(
        self,
        sender: Optional[str] = None,
        max_results: int = 100,
    ) -> List[Email]:
        """
        Get all unread emails, optionally filtered by sender.

        Args:
            sender: Filter by sender email address
            max_results: Maximum number of emails to return

        Returns:
            List of unread Email objects
        """
        logger.info(f"Fetching unread emails (sender={sender}, max={max_results})")

        filter = EmailFilter(is_unread=True, sender=sender)
        return self.gmail.list_messages(filter=filter, max_results=max_results)

    def search_emails(
        self,
        query: str,
        max_results: int = 100,
    ) -> List[Email]:
        """
        Search emails using Gmail search syntax.

        Args:
            query: Gmail search query
            max_results: Maximum number of results

        Returns:
            List of matching Email objects
        """
        logger.info(f"Searching emails: {query}")

        filter = EmailFilter(query=query)
        return self.gmail.list_messages(filter=filter, max_results=max_results)

    def get_recent_emails(
        self,
        days: int = 7,
        max_results: int = 100,
    ) -> List[Email]:
        """
        Get emails from the last N days.

        Args:
            days: Number of days to look back
            max_results: Maximum number of emails

        Returns:
            List of Email objects
        """
        after_date = datetime.now() - timedelta(days=days)
        logger.info(f"Fetching emails from last {days} days")

        filter = EmailFilter(after_date=after_date)
        return self.gmail.list_messages(filter=filter, max_results=max_results)

    def send_email(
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
            attachments: Files to attach

        Returns:
            Sent Email object
        """
        logger.info(f"Sending email to {to}: {subject}")

        return self.gmail.send_message(
            to=to,
            subject=subject,
            body=body,
            body_html=body_html,
            cc=cc,
            bcc=bcc,
            attachments=attachments,
        )

    def organize_by_labels(
        self,
        emails: List[Email],
        label_rules: Dict[str, callable],
    ) -> None:
        """
        Organize emails by applying label rules.

        Args:
            emails: List of emails to organize
            label_rules: Dict mapping label names to filter functions
                Example: {"Important": lambda e: e.is_starred}
        """
        logger.info(f"Organizing {len(emails)} emails with {len(label_rules)} rules")

        for email in emails:
            labels_to_add = []

            for label_name, rule_func in label_rules.items():
                if rule_func(email):
                    labels_to_add.append(label_name)

            if labels_to_add:
                logger.debug(f"Adding labels to {email.id}: {labels_to_add}")
                self.gmail.modify_labels(email.id, add_labels=labels_to_add)

    # ===== AI-Powered Features =====

    def _ensure_claude(self) -> None:
        """Ensure Claude client is available."""
        if self.claude is None:
            raise ValueError(
                "Claude AI client not configured. "
                "Please provide claude_client to EmailManager or set HA_CLAUDE_API_KEY."
            )

    def extract_shipping_info(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract tracking information from shipping emails.

        Args:
            emails: Specific emails to analyze (fetches unread if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted TrackingInfo
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching unread emails for shipping analysis")
            emails = self.get_unread_emails(max_results=max_emails)

        logger.info(f"Extracting shipping info from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                content = email.get_content()

                # Skip emails with empty or very short content
                if not content or len(content.strip()) < 10:
                    logger.debug(f"Skipping email {email.id} - insufficient content")
                    continue

                tracking = self.claude.analyze_for_tracking(content)

                # Only include if valid tracking info found
                if tracking.tracking_number != "N/A":
                    results.append({
                        "email": email,
                        "tracking_info": tracking,
                    })
                    logger.debug(f"Found tracking: {tracking.tracking_number}")

            except Exception as e:
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                continue

        logger.info(f"Extracted {len(results)} tracking numbers")
        return results

    def extract_billing_info(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract billing information from invoice/bill emails.

        Args:
            emails: Specific emails to analyze (fetches unread if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted BillingInfo
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching unread emails for billing analysis")
            emails = self.get_unread_emails(max_results=max_emails)

        logger.info(f"Extracting billing info from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                content = email.get_content()

                # Skip emails with empty or very short content
                if not content or len(content.strip()) < 10:
                    logger.debug(f"Skipping email {email.id} - insufficient content")
                    continue

                billing = self.claude.analyze_for_billing(content)

                # Only include if valid billing info found
                if billing.amount != "N/A":
                    results.append({
                        "email": email,
                        "billing_info": billing,
                    })
                    logger.debug(f"Found bill: {billing.vendor} - {billing.amount}")

            except Exception as e:
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                continue

        logger.info(f"Extracted {len(results)} bills")
        return results

    def extract_meetings(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract meeting information from emails.

        Args:
            emails: Specific emails to analyze (fetches recent if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted MeetingInfo
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching recent emails for meeting analysis")
            emails = self.get_recent_emails(days=7, max_results=max_emails)

        logger.info(f"Extracting meeting info from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                meeting = self.claude.analyze_for_meetings(email.get_content())
                results.append({
                    "email": email,
                    "meeting_info": meeting,
                })
                logger.debug(f"Found meeting: {meeting.title}")

            except Exception as e:
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                continue

        logger.info(f"Extracted {len(results)} meetings")
        return results

    def extract_action_items(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract action items from emails.

        Args:
            emails: Specific emails to analyze (fetches unread if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted ActionItems
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching unread emails for action item analysis")
            emails = self.get_unread_emails(max_results=max_emails)

        logger.info(f"Extracting action items from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                actions = self.claude.extract_action_items(email.get_content())

                # Only include if action items found
                if actions.items:
                    results.append({
                        "email": email,
                        "action_items": actions,
                    })
                    logger.debug(f"Found {len(actions.items)} action items")

            except Exception as e:
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                continue

        logger.info(f"Extracted action items from {len(results)} emails")
        return results

    def summarize_emails(
        self,
        emails: List[Email],
    ) -> List[Dict[str, Any]]:
        """
        Generate AI summaries for a list of emails.

        Args:
            emails: Emails to summarize

        Returns:
            List of dicts with email and EmailSummary
        """
        self._ensure_claude()

        logger.info(f"Summarizing {len(emails)} emails")

        results = []
        for email in emails:
            try:
                summary = self.claude.summarize_email(email.get_content())
                results.append({
                    "email": email,
                    "summary": summary,
                })

            except Exception as e:
                logger.warning(f"Failed to summarize email {email.id}: {e}")
                continue

        logger.info(f"Summarized {len(results)} emails")
        return results

    def smart_categorize(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 100,
    ) -> Dict[str, List[Email]]:
        """
        Automatically categorize emails using AI.

        Args:
            emails: Emails to categorize (fetches unread if None)
            max_emails: Maximum emails to process

        Returns:
            Dict mapping categories to lists of emails
        """
        self._ensure_claude()

        if emails is None:
            emails = self.get_unread_emails(max_results=max_emails)

        logger.info(f"Categorizing {len(emails)} emails")

        categories: Dict[str, List[Email]] = {}

        for email in emails:
            try:
                summary = self.claude.summarize_email(email.get_content())
                category = summary.category

                if category not in categories:
                    categories[category] = []

                categories[category].append(email)

            except Exception as e:
                logger.warning(f"Failed to categorize email {email.id}: {e}")
                continue

        logger.info(f"Categorized into {len(categories)} categories")
        for category, emails_list in categories.items():
            logger.info(f"  {category}: {len(emails_list)} emails")

        return categories

    def extract_flights(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract flight information from travel emails.

        Args:
            emails: Specific emails to analyze (fetches recent if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted FlightInfo
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching recent emails for flight analysis")
            emails = self.get_recent_emails(days=30, max_results=max_emails)

        logger.info(f"Extracting flight info from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                content = email.get_content()

                # Skip emails with empty or very short content
                if not content or len(content.strip()) < 10:
                    logger.debug(f"Skipping email {email.id} - insufficient content (length: {len(content)})")
                    continue

                flight = self.claude.analyze_for_flights(content)

                # Only include if valid flight info found
                if flight.confirmation_number != "N/A":
                    results.append({
                        "email": email,
                        "flight_info": flight,
                    })
                    logger.debug(f"Found flight: {flight.airline} {flight.flight_number}")

            except Exception as e:
                import traceback
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                logger.warning(f"Full error: {traceback.format_exc()}")
                logger.warning(f"Email subject: {email.subject}")
                logger.warning(f"Email sender: {email.sender}")
                logger.warning(f"Email content preview: {email.get_content()[:500]}")
                continue

        logger.info(f"Extracted {len(results)} flights")
        return results

    def extract_hotels(
        self,
        emails: Optional[List[Email]] = None,
        max_emails: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract hotel reservation information from travel emails.

        Args:
            emails: Specific emails to analyze (fetches recent if None)
            max_emails: Maximum emails to process

        Returns:
            List of dicts with email and extracted HotelInfo
        """
        self._ensure_claude()

        if emails is None:
            logger.info("Fetching recent emails for hotel analysis")
            emails = self.get_recent_emails(days=30, max_results=max_emails)

        logger.info(f"Extracting hotel info from {len(emails)} emails")

        results = []
        for email in emails:
            try:
                content = email.get_content()

                # Skip emails with empty or very short content
                if not content or len(content.strip()) < 10:
                    logger.debug(f"Skipping email {email.id} - insufficient content")
                    continue

                hotel = self.claude.analyze_for_hotels(content)

                # Only include if valid hotel info found
                if hotel.confirmation_number != "N/A":
                    results.append({
                        "email": email,
                        "hotel_info": hotel,
                    })
                    logger.debug(f"Found hotel: {hotel.hotel_name}")

            except Exception as e:
                logger.warning(f"Failed to extract from email {email.id}: {e}")
                continue

        logger.info(f"Extracted {len(results)} hotel reservations")
        return results
