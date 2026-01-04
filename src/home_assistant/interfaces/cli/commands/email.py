"""
CLI commands for email operations.

This module provides Click commands for Gmail integration and AI-powered email analysis.
"""

from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from home_assistant.config.settings import settings
from home_assistant.core.auth import AuthHandler
from home_assistant.services.gmail.client import GmailClient
from home_assistant.services.claude.client import ClaudeClient
from home_assistant.services.calendar.client import CalendarClient
from home_assistant.services.calendar.helpers import flight_to_calendar_event
from home_assistant.business_logic.email_manager import EmailManager
from home_assistant.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)


def get_email_manager(include_claude: bool = False) -> EmailManager:
    """
    Create and return an EmailManager instance.

    Args:
        include_claude: Whether to initialize Claude client

    Returns:
        Configured EmailManager
    """
    auth = AuthHandler()
    gmail_client = GmailClient(auth)

    claude_client = None
    if include_claude:
        try:
            claude_client = ClaudeClient()
        except Exception as e:
            console.print(f"[yellow]Warning: Claude AI not available: {e}[/yellow]")
            console.print("[yellow]AI features will be disabled.[/yellow]\n")

    return EmailManager(gmail_client, claude_client)


@click.group()
def email():
    """Email management commands."""
    pass


@email.command()
@click.option("--sender", help="Filter by sender email address")
@click.option("--max-results", default=50, help="Maximum number of emails to show")
def list_unread(sender: Optional[str], max_results: int):
    """List all unread emails."""
    try:
        manager = get_email_manager()

        with console.status("[bold green]Fetching unread emails..."):
            emails = manager.get_unread_emails(sender=sender, max_results=max_results)

        if not emails:
            console.print("[yellow]No unread emails found.[/yellow]")
            return

        # Create table
        table = Table(title=f"Unread Emails ({len(emails)})", box=box.ROUNDED)
        table.add_column("From", style="cyan", no_wrap=True)
        table.add_column("Subject", style="magenta")
        table.add_column("Date", style="green")
        table.add_column("Snippet", style="dim")

        for email in emails:
            date_str = email.date.strftime("%Y-%m-%d %H:%M") if email.date else "Unknown"
            table.add_row(
                email.sender[:40],
                email.subject[:50],
                date_str,
                email.snippet[:60] + "..." if len(email.snippet) > 60 else email.snippet,
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Failed to list unread emails")


@email.command()
@click.argument("query")
@click.option("--max-results", default=50, help="Maximum number of results")
def search(query: str, max_results: int):
    """Search emails using Gmail search syntax."""
    try:
        manager = get_email_manager()

        with console.status(f"[bold green]Searching: {query}..."):
            emails = manager.search_emails(query, max_results=max_results)

        if not emails:
            console.print("[yellow]No emails found.[/yellow]")
            return

        # Create table
        table = Table(title=f"Search Results ({len(emails)})", box=box.ROUNDED)
        table.add_column("From", style="cyan")
        table.add_column("Subject", style="magenta")
        table.add_column("Date", style="green")

        for email in emails:
            date_str = email.date.strftime("%Y-%m-%d") if email.date else "Unknown"
            table.add_row(email.sender[:40], email.subject[:60], date_str)

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Failed to search emails")


@email.command()
@click.option("--to", prompt="Recipient email", help="Recipient email address")
@click.option("--subject", prompt="Subject", help="Email subject")
@click.option("--body", prompt="Message body", help="Email body text")
@click.option("--attach", multiple=True, type=click.Path(exists=True), help="Files to attach")
def send(to: str, subject: str, body: str, attach: tuple):
    """Send an email."""
    try:
        manager = get_email_manager()

        attachments = [Path(f) for f in attach] if attach else None

        with console.status("[bold green]Sending email..."):
            sent_email = manager.send_email(
                to=to,
                subject=subject,
                body=body,
                attachments=attachments,
            )

        console.print(Panel.fit(
            f"[bold green]Email sent successfully![/bold green]\n\n"
            f"To: {to}\n"
            f"Subject: {subject}\n"
            f"ID: {sent_email.id}",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error sending email: {e}[/red]")
        logger.exception("Failed to send email")


@email.command()
@click.option(
    "--type",
    "extraction_type",
    type=click.Choice(["shipping", "billing", "meeting", "action_items", "flight", "hotel"]),
    required=True,
    help="Type of information to extract",
)
@click.option("--filter", "search_filter", help="Gmail search filter (e.g., 'from:airline.com is:unread')")
@click.option("--max-emails", default=50, help="Maximum emails to analyze")
@click.option("--add-to-calendar", is_flag=True, help="Add extracted flight events to Google Calendar")
def analyze(extraction_type: str, search_filter: str, max_emails: int, add_to_calendar: bool):
    """Analyze emails with AI to extract structured information."""
    try:
        manager = get_email_manager(include_claude=True)

        if manager.claude is None:
            console.print("[red]Error: Claude AI client not configured.[/red]")
            console.print("Please set HA_CLAUDE_API_KEY environment variable.")
            return

        with console.status(f"[bold green]Analyzing emails for {extraction_type}..."):
            # Fetch emails using search filter if provided
            emails = None
            if search_filter:
                emails = manager.search_emails(query=search_filter, max_results=max_emails)
                if not emails:
                    console.print("[yellow]No emails found matching filter.[/yellow]")
                    return

            if extraction_type == "shipping":
                results = manager.extract_shipping_info(
                    emails=emails,
                    max_emails=max_emails,
                )
                display_shipping_results(results)

            elif extraction_type == "billing":
                results = manager.extract_billing_info(
                    emails=emails,
                    max_emails=max_emails,
                )
                display_billing_results(results)

            elif extraction_type == "meeting":
                results = manager.extract_meetings(emails=emails, max_emails=max_emails)
                display_meeting_results(results)

            elif extraction_type == "action_items":
                results = manager.extract_action_items(emails=emails, max_emails=max_emails)
                display_action_items_results(results)

            elif extraction_type == "flight":
                results = manager.extract_flights(
                    emails=emails,
                    max_emails=max_emails,
                )

                # Add to calendar if flag is set
                if add_to_calendar and results:
                    try:
                        auth = AuthHandler()
                        calendar_client = CalendarClient(auth)
                        gmail_client = manager.gmail
                        added_count = 0

                        for result in results:
                            try:
                                flight = result["flight_info"]
                                email = result["email"]

                                # Create calendar event
                                calendar_event = flight_to_calendar_event(flight)
                                calendar_client.create_event("primary", calendar_event)

                                # Mark email as read
                                gmail_client.mark_as_read(email.id)

                                added_count += 1
                            except Exception as e:
                                logger.warning(f"Failed to add flight to calendar: {e}")
                                continue

                        if added_count > 0:
                            console.print(f"\n[green]✓ Added {added_count} flight(s) to calendar and marked as read[/green]")
                    except Exception as e:
                        console.print(f"[red]Failed to add flights to calendar: {e}[/red]")

                display_flight_results(results)

            elif extraction_type == "hotel":
                results = manager.extract_hotels(
                    emails=emails,
                    max_emails=max_emails,
                )
                display_hotel_results(results)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception(f"Failed to analyze emails for {extraction_type}")


def display_shipping_results(results):
    """Display shipping/tracking information in a table."""
    if not results:
        console.print("[yellow]No tracking information found.[/yellow]")
        return

    table = Table(title=f"Shipping Information ({len(results)})", box=box.ROUNDED)
    table.add_column("Sender", style="cyan")
    table.add_column("Tracking Number", style="green")
    table.add_column("Carrier", style="blue")
    table.add_column("Est. Delivery", style="magenta")
    table.add_column("Product", style="dim")

    for item in results:
        email = item["email"]
        tracking = item["tracking_info"]

        table.add_row(
            tracking.sender or email.sender[:30],
            tracking.tracking_number,
            tracking.carrier,
            tracking.estimated_delivery or "Unknown",
            (tracking.product_name[:30] if tracking.product_name else "N/A"),
        )

    console.print(table)


def display_billing_results(results):
    """Display billing information in a table."""
    if not results:
        console.print("[yellow]No billing information found.[/yellow]")
        return

    table = Table(title=f"Billing Information ({len(results)})", box=box.ROUNDED)
    table.add_column("Vendor", style="cyan")
    table.add_column("Amount", style="green")
    table.add_column("Due Date", style="yellow")
    table.add_column("Invoice #", style="blue")
    table.add_column("Description", style="dim")

    for item in results:
        billing = item["billing_info"]

        table.add_row(
            billing.vendor[:30],
            billing.amount,
            billing.due_date or "N/A",
            billing.invoice_number or "N/A",
            (billing.description[:40] if billing.description else "N/A"),
        )

    console.print(table)


def display_meeting_results(results):
    """Display meeting information in a table."""
    if not results:
        console.print("[yellow]No meeting information found.[/yellow]")
        return

    table = Table(title=f"Meetings ({len(results)})", box=box.ROUNDED)
    table.add_column("Title", style="cyan")
    table.add_column("Date/Time", style="green")
    table.add_column("Duration", style="blue")
    table.add_column("Location", style="magenta")
    table.add_column("Organizer", style="dim")

    for item in results:
        meeting = item["meeting_info"]

        table.add_row(
            meeting.title[:40],
            meeting.date_time,
            meeting.duration or "N/A",
            (meeting.location[:30] if meeting.location else "N/A"),
            meeting.organizer or "N/A",
        )

    console.print(table)


def display_action_items_results(results):
    """Display action items."""
    if not results:
        console.print("[yellow]No action items found.[/yellow]")
        return

    for i, item in enumerate(results, 1):
        email = item["email"]
        actions = item["action_items"]

        panel_content = f"[bold]From:[/bold] {email.sender}\n"
        panel_content += f"[bold]Subject:[/bold] {email.subject}\n\n"

        panel_content += "[bold]Action Items:[/bold]\n"
        for j, action in enumerate(actions.items, 1):
            panel_content += f"  {j}. {action}\n"

        if actions.deadline:
            panel_content += f"\n[bold yellow]Deadline:[/bold yellow] {actions.deadline}"

        if actions.priority:
            priority_color = {
                "high": "red",
                "medium": "yellow",
                "low": "green"
            }.get(actions.priority.lower(), "white")
            panel_content += f"\n[bold {priority_color}]Priority:[/bold {priority_color}] {actions.priority}"

        console.print(Panel(panel_content, title=f"Email {i}/{len(results)}", border_style="blue"))


def display_flight_results(results):
    """Display flight information in a table."""
    if not results:
        console.print("[yellow]No flight information found.[/yellow]")
        return

    table = Table(title=f"Flight Information ({len(results)})", box=box.ROUNDED)
    table.add_column("Airline", style="cyan")
    table.add_column("Flight", style="blue")
    table.add_column("FROM", style="green")
    table.add_column("TO", style="green")
    table.add_column("Departure", style="magenta")
    table.add_column("Arrival", style="magenta")
    table.add_column("Confirmation", style="yellow")
    table.add_column("Passengers", style="dim")

    for item in results:
        flight = item["flight_info"]

        # Format departure time
        from datetime import datetime
        try:
            dt = datetime.fromisoformat(flight.departure_datetime)
            departure = dt.strftime("%b %d, %I:%M %p").replace(" 0", " ")
        except:
            departure = flight.departure_datetime

        # Format arrival time
        try:
            dt = datetime.fromisoformat(flight.arrival_datetime)
            arrival = dt.strftime("%b %d, %I:%M %p").replace(" 0", " ")
        except:
            arrival = flight.arrival_datetime if flight.arrival_datetime else "N/A"

        # Format passenger info
        if flight.passengers:
            passengers_str = ", ".join([p.name for p in flight.passengers])
        else:
            passengers_str = "N/A"

        table.add_row(
            flight.airline[:20],
            flight.flight_number or "N/A",
            flight.departure_airport,
            flight.arrival_airport,
            departure,
            arrival,
            flight.confirmation_number[:15],
            passengers_str,
        )

    console.print(table)


def display_hotel_results(results):
    """Display hotel reservation information in a table."""
    if not results:
        console.print("[yellow]No hotel information found.[/yellow]")
        return

    table = Table(title=f"Hotel Reservations ({len(results)})", box=box.ROUNDED)
    table.add_column("Hotel", style="cyan")
    table.add_column("Check-in", style="green")
    table.add_column("Check-out", style="yellow")
    table.add_column("Nights", style="blue")
    table.add_column("Confirmation", style="magenta")
    table.add_column("Total", style="green")

    for item in results:
        hotel = item["hotel_info"]

        # Calculate nights if not provided
        nights = str(hotel.number_of_nights) if hotel.number_of_nights else "N/A"

        table.add_row(
            hotel.hotel_name[:30],
            hotel.check_in_date,
            hotel.check_out_date,
            nights,
            hotel.confirmation_number[:15],
            hotel.total_price or "N/A",
        )

    console.print(table)


@email.command()
@click.option("--max-emails", default=50, help="Maximum emails to categorize")
def categorize(max_emails: int):
    """Automatically categorize unread emails using AI."""
    try:
        manager = get_email_manager(include_claude=True)

        if manager.claude is None:
            console.print("[red]Error: Claude AI client not configured.[/red]")
            return

        with console.status("[bold green]Categorizing emails with AI..."):
            categories = manager.smart_categorize(max_emails=max_emails)

        if not categories:
            console.print("[yellow]No emails to categorize.[/yellow]")
            return

        # Display results
        for category, emails in sorted(categories.items()):
            table = Table(title=f"{category.title()} ({len(emails)})", box=box.SIMPLE)
            table.add_column("From", style="cyan")
            table.add_column("Subject", style="magenta")

            for email in emails[:10]:  # Show first 10 per category
                table.add_row(email.sender[:30], email.subject[:50])

            console.print(table)
            console.print()

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("Failed to categorize emails")
