"""
Helper functions for calendar operations.

This module provides utilities for converting extracted information (like flights)
into calendar events.
"""

from datetime import datetime
from typing import Optional

from home_assistant.services.calendar.models import CalendarEvent
from home_assistant.services.calendar.airport_timezones import get_airport_timezone
from home_assistant.services.claude.extractors import FlightInfo
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)


def flight_to_calendar_event(
    flight: FlightInfo,
) -> CalendarEvent:
    """
    Convert flight information to a calendar event.

    Uses airport-specific timezones for departure and arrival times.

    Args:
        flight: FlightInfo extracted from email

    Returns:
        CalendarEvent ready to be created with proper local timezones

    Raises:
        ValueError: If flight datetime cannot be parsed
    """
    try:
        # Parse datetime strings
        start_dt = datetime.fromisoformat(flight.departure_datetime.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(flight.arrival_datetime.replace("Z", "+00:00"))

        # Get timezones for departure and arrival airports
        departure_tz = get_airport_timezone(flight.departure_airport)
        arrival_tz = get_airport_timezone(flight.arrival_airport)

        logger.info(f"Flight {flight.departure_airport} → {flight.arrival_airport}: "
                   f"Using timezones {departure_tz} → {arrival_tz}")

        # Format times for the title
        departure_time_str = start_dt.strftime("%I:%M %p").lstrip("0")  # Remove leading zero
        arrival_time_str = end_dt.strftime("%I:%M %p").lstrip("0")

        # Create event summary with times
        summary = f"{flight.departure_airport} ({departure_time_str}) → {flight.arrival_airport} ({arrival_time_str})"

        # Create event description
        description_parts = []
        description_parts.append(f"**Flight Details**")
        description_parts.append(f"Airline: {flight.airline}")
        if flight.flight_number:
            description_parts.append(f"Flight Number: {flight.flight_number}")
        description_parts.append(f"Confirmation: {flight.confirmation_number}")
        description_parts.append(f"")
        description_parts.append(f"**Departure**")
        description_parts.append(f"Airport: {flight.departure_airport}")
        description_parts.append(f"Time: {start_dt.strftime('%b %d, %Y %I:%M %p').replace(' 0', ' ')} ({departure_tz})")
        if flight.terminal:
            description_parts.append(f"Terminal: {flight.terminal}")
        if flight.gate:
            description_parts.append(f"Gate: {flight.gate}")
        description_parts.append(f"")
        description_parts.append(f"**Arrival**")
        description_parts.append(f"Airport: {flight.arrival_airport}")
        description_parts.append(f"Time: {end_dt.strftime('%b %d, %Y %I:%M %p').replace(' 0', ' ')} ({arrival_tz})")
        description_parts.append(f"")

        # Display passenger information
        if flight.passengers:
            if len(flight.passengers) == 1:
                description_parts.append(f"**Passenger**")
            else:
                description_parts.append(f"**Passengers**")

            for passenger in flight.passengers:
                seat_info = f" - Seat: {passenger.seat}" if passenger.seat else ""
                description_parts.append(f"• {passenger.name}{seat_info}")

        description = "\n".join(description_parts)

        # Create location string
        location = f"{flight.departure_airport} Airport"

        return CalendarEvent(
            summary=summary,
            description=description,
            location=location,
            start_datetime=start_dt,
            end_datetime=end_dt,
            start_timezone=departure_tz,
            end_timezone=arrival_tz,
            attendees=["kevinlin@gmail.com", "obscureas@gmail.com"],
        )

    except (ValueError, AttributeError) as e:
        logger.error(f"Failed to convert flight to calendar event: {e}")
        raise ValueError(f"Invalid flight datetime format: {e}") from e
