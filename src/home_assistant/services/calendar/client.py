"""
Google Calendar API client wrapper.

This module provides a clean interface to the Google Calendar API, handling
authentication, error handling, and data transformation.
"""

from datetime import datetime, timedelta
from typing import List, Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from home_assistant.core.auth import AuthHandler
from home_assistant.core.exceptions import CalendarAPIError
from home_assistant.services.calendar.models import CalendarEvent
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)


class CalendarClient:
    """
    Client for interacting with Google Calendar API.

    Provides methods for creating, reading, updating, and deleting calendar events.
    """

    def __init__(self, auth_handler: AuthHandler):
        """
        Initialize Calendar client.

        Args:
            auth_handler: Authenticated handler for Google OAuth2
        """
        self.auth_handler = auth_handler
        self._service = None

    @property
    def service(self):
        """Get or create Calendar API service instance."""
        if self._service is None:
            creds = self.auth_handler.get_credentials()
            self._service = build("calendar", "v3", credentials=creds)
        return self._service

    def create_event(
        self,
        calendar_id: str,
        event: CalendarEvent,
    ) -> CalendarEvent:
        """
        Create a new calendar event.

        Args:
            calendar_id: Calendar ID (use 'primary' for main calendar)
            event: CalendarEvent to create

        Returns:
            Created CalendarEvent with ID populated

        Raises:
            CalendarAPIError: If API request fails
        """
        try:
            logger.info(f"Creating calendar event: {event.summary}")

            event_body = event.to_google_event()

            created_event = (
                self.service.events()
                .insert(calendarId=calendar_id, body=event_body, sendUpdates="all")
                .execute()
            )

            logger.info(f"Event created: {created_event['id']}")
            return CalendarEvent.from_google_event(created_event)

        except HttpError as e:
            logger.error(f"Calendar API error: {e}")
            raise CalendarAPIError(f"Failed to create event: {e}") from e

    def get_event(
        self,
        calendar_id: str,
        event_id: str,
    ) -> CalendarEvent:
        """
        Get a specific calendar event by ID.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID

        Returns:
            CalendarEvent instance

        Raises:
            CalendarAPIError: If API request fails
        """
        try:
            logger.debug(f"Fetching event: {event_id}")

            event = (
                self.service.events()
                .get(calendarId=calendar_id, eventId=event_id)
                .execute()
            )

            return CalendarEvent.from_google_event(event)

        except HttpError as e:
            logger.error(f"Calendar API error: {e}")
            raise CalendarAPIError(f"Failed to get event {event_id}: {e}") from e

    def list_events(
        self,
        calendar_id: str,
        time_min: Optional[datetime] = None,
        time_max: Optional[datetime] = None,
        max_results: int = 100,
    ) -> List[CalendarEvent]:
        """
        List calendar events within a time range.

        Args:
            calendar_id: Calendar ID
            time_min: Minimum start time (defaults to now)
            time_max: Maximum start time
            max_results: Maximum number of events to return

        Returns:
            List of CalendarEvent objects

        Raises:
            CalendarAPIError: If API request fails
        """
        try:
            if time_min is None:
                time_min = datetime.utcnow()

            logger.info(f"Listing events from {time_min}")

            events_result = (
                self.service.events()
                .list(
                    calendarId=calendar_id,
                    timeMin=time_min.isoformat() + "Z",
                    timeMax=time_max.isoformat() + "Z" if time_max else None,
                    maxResults=max_results,
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )

            events = events_result.get("items", [])
            logger.info(f"Found {len(events)} events")

            return [CalendarEvent.from_google_event(e) for e in events]

        except HttpError as e:
            logger.error(f"Calendar API error: {e}")
            raise CalendarAPIError(f"Failed to list events: {e}") from e

    def update_event(
        self,
        calendar_id: str,
        event_id: str,
        event: CalendarEvent,
    ) -> CalendarEvent:
        """
        Update an existing calendar event.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID to update
            event: Updated CalendarEvent

        Returns:
            Updated CalendarEvent

        Raises:
            CalendarAPIError: If API request fails
        """
        try:
            logger.info(f"Updating event: {event_id}")

            event_body = event.to_google_event()

            updated_event = (
                self.service.events()
                .update(calendarId=calendar_id, eventId=event_id, body=event_body)
                .execute()
            )

            logger.info(f"Event updated: {updated_event['id']}")
            return CalendarEvent.from_google_event(updated_event)

        except HttpError as e:
            logger.error(f"Calendar API error: {e}")
            raise CalendarAPIError(f"Failed to update event {event_id}: {e}") from e

    def delete_event(
        self,
        calendar_id: str,
        event_id: str,
    ) -> None:
        """
        Delete a calendar event.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID to delete

        Raises:
            CalendarAPIError: If API request fails
        """
        try:
            logger.info(f"Deleting event: {event_id}")

            self.service.events().delete(
                calendarId=calendar_id, eventId=event_id
            ).execute()

            logger.info(f"Event deleted: {event_id}")

        except HttpError as e:
            logger.error(f"Calendar API error: {e}")
            raise CalendarAPIError(f"Failed to delete event {event_id}: {e}") from e
