#!/usr/bin/env python3
"""
Interactive script to help users set up Google OAuth credentials.

This script guides users through the process of obtaining and configuring
OAuth credentials for Gmail and Calendar APIs.
"""

import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from home_assistant.config.settings import settings

console = Console()


def main():
    """Run the interactive credentials setup wizard."""
    console.print(Panel.fit(
        "[bold blue]Home Assistant - OAuth Credentials Setup[/bold blue]",
        border_style="blue"
    ))

    console.print("\n[yellow]This wizard will help you set up Google OAuth credentials.[/yellow]\n")

    console.print("[bold]Step 1:[/bold] Create a Google Cloud Project")
    console.print("1. Go to: https://console.cloud.google.com/")
    console.print("2. Create a new project or select an existing one")
    console.print("3. Enable Gmail API and Google Calendar API")
    console.print("4. Go to 'Credentials' → 'Create Credentials' → 'OAuth client ID'")
    console.print("5. Select 'Desktop app' as the application type")
    console.print("6. Download the JSON file\n")

    if not Confirm.ask("Have you downloaded the client_secret.json file?"):
        console.print("[red]Please complete the steps above and run this script again.[/red]")
        sys.exit(1)

    # Get path to downloaded file
    console.print("\n[bold]Step 2:[/bold] Locate the downloaded file")
    default_path = str(Path.home() / "Downloads" / "client_secret.json")
    source_path = Prompt.ask(
        "Enter the path to your downloaded client_secret.json",
        default=default_path
    )

    source_file = Path(source_path)
    if not source_file.exists():
        console.print(f"[red]Error: File not found at {source_path}[/red]")
        sys.exit(1)

    # Ensure credentials directory exists
    settings.ensure_directories()

    # Copy file to credentials directory
    dest_path = settings.client_secret_path
    console.print(f"\n[bold]Step 3:[/bold] Installing credentials")
    console.print(f"Copying to: {dest_path}")

    try:
        import shutil
        shutil.copy2(source_file, dest_path)
        console.print("[green]✓ Credentials file installed successfully![/green]")
    except Exception as e:
        console.print(f"[red]Error copying file: {e}[/red]")
        sys.exit(1)

    # Offer to run authentication
    console.print("\n[bold]Step 4:[/bold] Authenticate")
    if Confirm.ask("Would you like to authenticate now?", default=True):
        try:
            from home_assistant.core.auth import AuthHandler

            console.print("\n[yellow]Opening browser for authentication...[/yellow]")
            auth = AuthHandler()
            creds = auth.authenticate()

            console.print("[green]✓ Authentication successful![/green]")
            console.print(f"Token saved to: {settings.token_path}\n")

            console.print(Panel.fit(
                "[bold green]Setup Complete![/bold green]\n\n"
                "You can now use the home-assistant CLI:\n"
                "  [cyan]home-assistant email list-unread[/cyan]\n"
                "  [cyan]home-assistant calendar today[/cyan]",
                border_style="green"
            ))

        except Exception as e:
            console.print(f"[red]Authentication failed: {e}[/red]")
            console.print("\nYou can try again later by running:")
            console.print("  [cyan]home-assistant setup auth[/cyan]")
            sys.exit(1)
    else:
        console.print("\nYou can authenticate later by running:")
        console.print("  [cyan]home-assistant setup auth[/cyan]")


if __name__ == "__main__":
    main()
