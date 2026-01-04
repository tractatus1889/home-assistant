"""
Pydantic models for Google Calendar data structures.

This module defines type-safe models for calendar events and related entities.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class CalendarEvent(BaseModel):
    """Represents a Google Calendar event."""

    id: Optional[str] = None
    summary: str = Field(description="Event title/summary")
    description: Optional[str] = Field(None, description="Event description")
    location: Optional[str] = Field(None, description="Event location")
    start_datetime: datetime = Field(description="Event start date and time")
    end_datetime: datetime = Field(description="Event end date and time")
    start_timezone: str = Field(default="UTC", description="Timezone for start time")
    end_timezone: str = Field(default="UTC", description="Timezone for end time")
    attendees: Optional[List[str]] = Field(None, description="List of attendee emails")
    html_link: Optional[str] = Field(None, description="Link to event in Google Calendar")

    class Config:
        populate_by_name = True

    @classmethod
    def from_google_event(cls, event: dict) -> "CalendarEvent":
        """
        Create a CalendarEvent instance from Google Calendar API event format.

        Args:
            event: Raw event dict from Google Calendar API

        Returns:
            CalendarEvent instance
        """
        # Parse start and end times
        start = event.get("start", {})
        end = event.get("end", {})

        # Handle both dateTime (specific time) and date (all-day) events
        start_dt = start.get("dateTime") or start.get("date")
        end_dt = end.get("dateTime") or end.get("date")
        start_timezone = start.get("timeZone", "UTC")
        end_timezone = end.get("timeZone", "UTC")

        # Parse attendees
        attendees = None
        if "attendees" in event:
            attendees = [a.get("email") for a in event["attendees"] if "email" in a]

        return cls(
            id=event.get("id"),
            summary=event.get("summary", ""),
            description=event.get("description"),
            location=event.get("location"),
            start_datetime=datetime.fromisoformat(start_dt.replace("Z", "+00:00")),
            end_datetime=datetime.fromisoformat(end_dt.replace("Z", "+00:00")),
            start_timezone=start_timezone,
            end_timezone=end_timezone,
            attendees=attendees,
            html_link=event.get("htmlLink"),
        )

    def to_google_event(self) -> dict:
        """
        Convert to Google Calendar API event format.

        Returns:
            Dict in Google Calendar API format
        """
        event = {
            "summary": self.summary,
            "start": {
                "dateTime": self.start_datetime.isoformat(),
                "timeZone": self.start_timezone,
            },
            "end": {
                "dateTime": self.end_datetime.isoformat(),
                "timeZone": self.end_timezone,
            },
        }

        if self.description:
            event["description"] = self.description

        if self.location:
            event["location"] = self.location

        if self.attendees:
            event["attendees"] = [{"email": email} for email in self.attendees]

        return event
