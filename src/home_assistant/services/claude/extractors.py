"""
Email extraction schemas and prompt templates for Claude AI.

This module defines Pydantic models for structured data extraction from emails
and prompt templates to guide Claude's analysis.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


# ===== Extraction Schemas =====

class TrackingInfo(BaseModel):
    """Shipping and tracking information extracted from emails."""

    tracking_number: str = Field(description="Package tracking number")
    carrier: str = Field(description="Shipping carrier (UPS, USPS, FedEx, etc.)")
    estimated_delivery: Optional[str] = Field(
        None, description="Estimated delivery date (YYYY-MM-DD format)"
    )
    status: Optional[str] = Field(None, description="Current shipment status")
    sender: Optional[str] = Field(None, description="Email sender/vendor")
    product_name: Optional[str] = Field(None, description="Product being shipped")


class BillingInfo(BaseModel):
    """Billing and invoice information extracted from emails."""

    vendor: str = Field(description="Company or vendor name")
    amount: str = Field(description="Total amount (with currency symbol)")
    due_date: Optional[str] = Field(
        None, description="Payment due date (YYYY-MM-DD format)"
    )
    invoice_number: Optional[str] = Field(None, description="Invoice or bill number")
    description: Optional[str] = Field(
        None, description="Brief description of the charge"
    )
    payment_method: Optional[str] = Field(
        None, description="Payment method (credit card last 4 digits, etc.)"
    )


class MeetingInfo(BaseModel):
    """Meeting details extracted from emails."""

    title: str = Field(description="Meeting title or subject")
    date_time: str = Field(description="Meeting date and time (ISO format)")
    duration: Optional[str] = Field(None, description="Meeting duration")
    location: Optional[str] = Field(None, description="Physical or virtual location")
    attendees: Optional[List[str]] = Field(None, description="List of attendees")
    agenda: Optional[str] = Field(None, description="Meeting agenda or purpose")
    meeting_link: Optional[str] = Field(None, description="Video conference link")
    organizer: Optional[str] = Field(None, description="Meeting organizer")


class ActionItems(BaseModel):
    """Action items and tasks extracted from emails."""

    items: List[str] = Field(description="List of action items or tasks")
    deadline: Optional[str] = Field(
        None, description="Deadline for completing tasks (YYYY-MM-DD format)"
    )
    priority: Optional[str] = Field(
        None, description="Priority level (high, medium, low)"
    )
    assigned_to: Optional[str] = Field(
        None, description="Person or team assigned"
    )


class EmailSummary(BaseModel):
    """Concise summary of an email."""

    summary: str = Field(description="Brief summary of the email (2-3 sentences)")
    category: str = Field(
        description="Email category (work, personal, bills, shopping, etc.)"
    )
    importance: str = Field(
        description="Importance level (high, medium, low)"
    )
    requires_action: bool = Field(
        description="Whether the email requires action from the user"
    )
    key_points: Optional[List[str]] = Field(
        None, description="Key points or highlights from the email"
    )


class PassengerInfo(BaseModel):
    """Information about a passenger on a flight."""

    name: str = Field(description="Passenger name")
    seat: Optional[str] = Field(None, description="Seat assignment")


class FlightInfo(BaseModel):
    """Flight information extracted from emails."""

    airline: str = Field(description="Airline name")
    confirmation_number: str = Field(description="Flight confirmation/booking number")
    flight_number: Optional[str] = Field(None, description="Flight number (e.g., UA123)")
    departure_airport: str = Field(description="Departure airport code or name (REQUIRED)")
    arrival_airport: str = Field(description="Arrival airport code or name (REQUIRED)")
    departure_datetime: str = Field(description="Departure date and time in ISO format (REQUIRED)")
    arrival_datetime: str = Field(description="Arrival date and time in ISO format (REQUIRED)")
    passengers: Optional[List[PassengerInfo]] = Field(None, description="List of passengers")
    terminal: Optional[str] = Field(None, description="Terminal information")
    gate: Optional[str] = Field(None, description="Gate number")


class HotelInfo(BaseModel):
    """Hotel reservation information extracted from emails."""

    hotel_name: str = Field(description="Hotel name")
    confirmation_number: str = Field(description="Reservation confirmation number")
    check_in_date: str = Field(description="Check-in date (YYYY-MM-DD)")
    check_out_date: str = Field(description="Check-out date (YYYY-MM-DD)")
    guest_name: Optional[str] = Field(None, description="Guest name")
    room_type: Optional[str] = Field(None, description="Room type/category")
    number_of_nights: Optional[int] = Field(None, description="Number of nights")
    total_price: Optional[str] = Field(
        None, description="Total price (with currency symbol)"
    )
    address: Optional[str] = Field(None, description="Hotel address")
    cancellation_policy: Optional[str] = Field(
        None, description="Cancellation policy summary"
    )


# ===== Prompt Templates =====

EXTRACTION_PROMPTS = {
    "shipping": """Extract shipping and tracking information from the following email.

Focus on finding:
- Tracking numbers (any format)
- Shipping carrier names (UPS, USPS, FedEx, DHL, etc.)
- Estimated delivery dates
- Current shipment status
- What is being shipped

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "tracking_number": "string",
  "carrier": "string",
  "estimated_delivery": "YYYY-MM-DD or null",
  "status": "string or null",
  "sender": "string or null",
  "product_name": "string or null"
}

If you cannot find specific information, use null for optional fields. If there is no tracking information at all in the email, return:
{
  "tracking_number": "N/A",
  "carrier": "Unknown",
  "estimated_delivery": null,
  "status": null,
  "sender": null,
  "product_name": null
}

Email content:
---
{email_content}
---

JSON output:""",

    "billing": """Extract billing and invoice information from the following email.

Focus on finding:
- Vendor or company name
- Total amount charged (include currency symbol)
- Due date for payment
- Invoice or bill number
- What the charge is for
- Payment method used

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "vendor": "string",
  "amount": "string (with currency symbol)",
  "due_date": "YYYY-MM-DD or null",
  "invoice_number": "string or null",
  "description": "string or null",
  "payment_method": "string or null"
}

If you cannot find specific information, use null for optional fields. If there is no billing information in the email, return:
{
  "vendor": "Unknown",
  "amount": "N/A",
  "due_date": null,
  "invoice_number": null,
  "description": null,
  "payment_method": null
}

Email content:
---
{email_content}
---

JSON output:""",

    "meeting": """Extract meeting details from the following email.

Focus on finding:
- Meeting title or subject
- Date and time (convert to ISO format: YYYY-MM-DDTHH:MM:SS)
- Duration
- Location (physical address or video conference platform)
- Attendees or participants
- Agenda or purpose
- Meeting link (Zoom, Google Meet, Teams, etc.)
- Organizer name

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "title": "string",
  "date_time": "ISO format datetime",
  "duration": "string or null",
  "location": "string or null",
  "attendees": ["string"] or null,
  "agenda": "string or null",
  "meeting_link": "string or null",
  "organizer": "string or null"
}

Email content:
---
{email_content}
---

JSON output:""",

    "action_items": """Extract action items, tasks, or to-dos from the following email.

Focus on finding:
- Specific tasks or actions requested
- Deadlines for completion
- Priority level
- Who is assigned to do them

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "items": ["string", "string"],
  "deadline": "YYYY-MM-DD or null",
  "priority": "high/medium/low or null",
  "assigned_to": "string or null"
}

If there are no action items in the email, return:
{
  "items": [],
  "deadline": null,
  "priority": null,
  "assigned_to": null
}

Email content:
---
{email_content}
---

JSON output:""",

    "summary": """Analyze the following email and provide a concise summary.

Determine:
- Brief summary (2-3 sentences)
- Category (work, personal, bills, shopping, travel, etc.)
- Importance level (high if urgent/important, medium if relevant, low if informational)
- Whether it requires action from the user
- Key points or highlights

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "summary": "string",
  "category": "string",
  "importance": "high/medium/low",
  "requires_action": true/false,
  "key_points": ["string"] or null
}

Email content:
---
{email_content}
---

JSON output:""",

    "flight": """Extract flight information from the following email.

CRITICAL FIELDS (must extract these):
- Departure airport (FROM airport - code like JFK or name)
- Arrival airport (TO airport - code like LAX or name)
- Departure date and time (MUST include time, not just date)
- Arrival date and time (MUST include time, not just date)

Also extract if available:
- Airline name
- Confirmation/booking number
- Flight number
- ALL passengers (names and seats)
- Terminal and gate information

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "airline": "string",
  "confirmation_number": "string",
  "flight_number": "string or null",
  "departure_airport": "string (REQUIRED - airport code or name)",
  "arrival_airport": "string (REQUIRED - airport code or name)",
  "departure_datetime": "YYYY-MM-DDTHH:MM:SS (REQUIRED - must include time)",
  "arrival_datetime": "YYYY-MM-DDTHH:MM:SS (REQUIRED - must include time)",
  "passengers": [
    {
      "name": "string",
      "seat": "string or null"
    }
  ] or null,
  "terminal": "string or null",
  "gate": "string or null"
}

PASSENGER NOTES:
- Extract ALL passengers listed in the email
- For each passenger, include their name and seat (if available)
- If there are multiple passengers, include them all in the passengers array

IMPORTANT: Always extract complete times (HH:MM:SS), not just dates. If exact seconds are not available, use :00 for seconds.

If you cannot find specific information, use null for optional fields. If there is no flight information in the email, return:
{
  "airline": "Unknown",
  "confirmation_number": "N/A",
  "flight_number": null,
  "departure_airport": "Unknown",
  "arrival_airport": "Unknown",
  "departure_datetime": "1970-01-01T00:00:00",
  "arrival_datetime": "1970-01-01T00:00:00",
  "passengers": null,
  "terminal": null,
  "gate": null
}

Email content:
---
{email_content}
---

JSON output:""",

    "hotel": """Extract hotel reservation information from the following email.

Focus on finding:
- Hotel name
- Confirmation/reservation number
- Check-in date
- Check-out date
- Guest name
- Room type or category
- Number of nights
- Total price
- Hotel address
- Cancellation policy

Return ONLY valid JSON matching this exact schema, with no additional text or explanation:
{
  "hotel_name": "string",
  "confirmation_number": "string",
  "check_in_date": "YYYY-MM-DD",
  "check_out_date": "YYYY-MM-DD",
  "guest_name": "string or null",
  "room_type": "string or null",
  "number_of_nights": number or null,
  "total_price": "string (with currency symbol) or null",
  "address": "string or null",
  "cancellation_policy": "string or null"
}

If you cannot find specific information, use null for optional fields. If there is no hotel information in the email, return:
{
  "hotel_name": "Unknown",
  "confirmation_number": "N/A",
  "check_in_date": "1970-01-01",
  "check_out_date": "1970-01-01",
  "guest_name": null,
  "room_type": null,
  "number_of_nights": null,
  "total_price": null,
  "address": null,
  "cancellation_policy": null
}

Email content:
---
{email_content}
---

JSON output:""",
}


# Map extraction types to their corresponding Pydantic models
EXTRACTION_SCHEMAS = {
    "shipping": TrackingInfo,
    "billing": BillingInfo,
    "meeting": MeetingInfo,
    "action_items": ActionItems,
    "summary": EmailSummary,
    "flight": FlightInfo,
    "hotel": HotelInfo,
}
