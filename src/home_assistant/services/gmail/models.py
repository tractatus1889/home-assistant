"""
Pydantic models for Gmail data structures.

This module defines type-safe models for emails, labels, and related Gmail entities.
"""

import base64
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator


class Label(BaseModel):
    """Represents a Gmail label."""

    id: str
    name: str
    type: str = "user"  # 'system' or 'user'
    message_list_visibility: Optional[str] = None
    label_list_visibility: Optional[str] = None


class EmailHeader(BaseModel):
    """Represents an email header (From, To, Subject, etc.)."""

    name: str
    value: str


class EmailAttachment(BaseModel):
    """Represents an email attachment."""

    filename: str
    mime_type: str
    size: int
    attachment_id: str


class Email(BaseModel):
    """Represents a Gmail email message."""

    id: str
    thread_id: str = Field(alias="threadId")
    label_ids: List[str] = Field(default_factory=list, alias="labelIds")
    snippet: str = ""
    sender: str = ""
    recipient: str = ""
    subject: str = ""
    date: Optional[datetime] = None
    body: str = ""
    body_html: str = ""
    attachments: List[EmailAttachment] = Field(default_factory=list)
    is_unread: bool = False
    is_starred: bool = False

    class Config:
        populate_by_name = True

    def get_content(self) -> str:
        """
        Get email content, preferring plain text but falling back to HTML.

        Returns:
            Email body content (plain text or HTML if plain text unavailable)
        """
        if self.body:
            return self.body
        elif self.body_html:
            return self.body_html
        else:
            return self.snippet  # Last resort: use snippet

    @validator("is_unread", pre=True, always=True)
    def set_is_unread(cls, v, values):
        """Determine if email is unread from label_ids."""
        if v is not None:
            return v
        return "UNREAD" in values.get("label_ids", [])

    @validator("is_starred", pre=True, always=True)
    def set_is_starred(cls, v, values):
        """Determine if email is starred from label_ids."""
        if v is not None:
            return v
        return "STARRED" in values.get("label_ids", [])

    @classmethod
    def from_gmail_message(cls, message: dict) -> "Email":
        """
        Create an Email instance from Gmail API message format.

        Args:
            message: Raw message dict from Gmail API

        Returns:
            Email instance
        """
        headers = {
            h["name"].lower(): h["value"]
            for h in message.get("payload", {}).get("headers", [])
        }

        # Extract body (recursively handle nested parts)
        body = ""
        body_html = ""
        payload = message.get("payload", {})

        def extract_body_from_part(part):
            """Recursively extract body from a MIME part."""
            nonlocal body, body_html

            mime_type = part.get("mimeType", "")

            # If this part has nested parts, recurse into them
            if "parts" in part:
                for subpart in part["parts"]:
                    extract_body_from_part(subpart)
            # Otherwise, check if this part contains body data
            elif mime_type == "text/plain" and not body:
                body_data = part.get("body", {}).get("data", "")
                if body_data:
                    body = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")
            elif mime_type == "text/html" and not body_html:
                body_data = part.get("body", {}).get("data", "")
                if body_data:
                    body_html = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")

        # Try to get body from parts (recursively)
        if "parts" in payload:
            for part in payload["parts"]:
                extract_body_from_part(part)

        # If no parts, try direct body
        if not body and "body" in payload:
            body_data = payload.get("body", {}).get("data", "")
            if body_data:
                body = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")

        # Parse date
        date = None
        if "date" in headers:
            try:
                from email.utils import parsedate_to_datetime
                date = parsedate_to_datetime(headers["date"])
            except Exception:
                pass

        # Extract attachments
        attachments = []
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("filename") and part.get("body", {}).get("attachmentId"):
                    attachments.append(EmailAttachment(
                        filename=part["filename"],
                        mime_type=part.get("mimeType", "application/octet-stream"),
                        size=part.get("body", {}).get("size", 0),
                        attachment_id=part["body"]["attachmentId"],
                    ))

        return cls(
            id=message["id"],
            threadId=message.get("threadId", message["id"]),
            labelIds=message.get("labelIds", []),
            snippet=message.get("snippet", ""),
            sender=headers.get("from", ""),
            recipient=headers.get("to", ""),
            subject=headers.get("subject", ""),
            date=date,
            body=body,
            body_html=body_html,
            attachments=attachments,
        )


class EmailFilter(BaseModel):
    """Filter criteria for searching emails."""

    sender: Optional[str] = None
    recipient: Optional[str] = None
    subject: Optional[str] = None
    has_attachment: Optional[bool] = None
    is_unread: Optional[bool] = None
    is_starred: Optional[bool] = None
    after_date: Optional[datetime] = None
    before_date: Optional[datetime] = None
    labels: Optional[List[str]] = None
    query: Optional[str] = None  # Raw Gmail query string

    def to_gmail_query(self) -> str:
        """
        Convert filter to Gmail search query string.

        Returns:
            Gmail API compatible query string
        """
        parts = []

        if self.sender:
            parts.append(f"from:{self.sender}")
        if self.recipient:
            parts.append(f"to:{self.recipient}")
        if self.subject:
            parts.append(f"subject:{self.subject}")
        if self.has_attachment is not None:
            parts.append("has:attachment" if self.has_attachment else "-has:attachment")
        if self.is_unread is not None:
            parts.append("is:unread" if self.is_unread else "-is:unread")
        if self.is_starred is not None:
            parts.append("is:starred" if self.is_starred else "-is:starred")
        if self.after_date:
            parts.append(f"after:{self.after_date.strftime('%Y/%m/%d')}")
        if self.before_date:
            parts.append(f"before:{self.before_date.strftime('%Y/%m/%d')}")
        if self.labels:
            for label in self.labels:
                parts.append(f"label:{label}")
        if self.query:
            parts.append(self.query)

        return " ".join(parts)
