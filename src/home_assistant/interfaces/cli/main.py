"""
Main CLI entry point for the home assistant application.

This module provides the main Click CLI application, combining all command groups
and providing global configuration options.
"""

import sys
import click
from rich.console import Console
from rich.panel import Panel

from home_assistant.config.settings import settings
from home_assistant.core.auth import AuthHandler
from home_assistant.core.exceptions import (
    AuthenticationError,
    CredentialsNotFoundError,
)
from home_assistant.interfaces.cli.commands.email import email
from home_assistant.utils.logger import get_logger, setup_logger

console = Console()
logger = get_logger(__name__)


@click.group()
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose output (DEBUG level logging)",
)
@click.option(
    "--config-dir",
    type=click.Path(),
    help=f"Configuration directory (default: {settings.CONFIG_DIR})",
)
@click.pass_context
def cli(ctx, verbose, config_dir):
    """
    Home Assistant - AI-powered Gmail and Calendar automation.

    A modular CLI tool for managing your Gmail and Google Calendar with
    intelligent AI-powered features powered by Claude.
    """
    # Ensure context object exists
    ctx.ensure_object(dict)

    # Update settings if config dir provided
    if config_dir:
        from pathlib import Path
        settings.CONFIG_DIR = Path(config_dir)
        settings.CREDENTIALS_DIR = settings.CONFIG_DIR / "credentials"

    # Ensure directories exist
    settings.ensure_directories()

    # Set log level
    log_level = "DEBUG" if verbose else settings.LOG_LEVEL
    setup_logger(__name__, level=log_level)

    # Store in context
    ctx.obj["verbose"] = verbose


@cli.group()
def setup():
    """Setup and configuration commands."""
    pass


@setup.command()
def auth():
    """
    Set up Google OAuth authentication.

    Opens a browser window for you to grant permissions to access
    Gmail and Google Calendar.
    """
    try:
        console.print(Panel.fit(
            "[bold blue]Google OAuth Setup[/bold blue]\n\n"
            "This will open a browser window for authentication.\n"
            "Please sign in and grant the requested permissions.",
            border_style="blue"
        ))

        # Ensure credentials directory exists
        settings.ensure_directories()

        # Check if client_secret.json exists
        if not settings.client_secret_path.exists():
            console.print(
                f"\n[red]Error: OAuth credentials not found at {settings.client_secret_path}[/red]\n"
            )
            console.print("[yellow]To set up OAuth credentials:[/yellow]")
            console.print("1. Go to: https://console.cloud.google.com/")
            console.print("2. Create a project and enable Gmail + Calendar APIs")
            console.print("3. Create OAuth 2.0 credentials (Desktop app)")
            console.print("4. Download the JSON file")
            console.print(f"5. Save it as: {settings.client_secret_path}\n")
            console.print("[cyan]Or run the setup wizard:[/cyan]")
            console.print(f"  python scripts/setup_credentials.py\n")
            sys.exit(1)

        # Perform authentication
        auth_handler = AuthHandler()

        with console.status("[bold green]Opening browser for authentication..."):
            creds = auth_handler.authenticate()

        console.print(Panel.fit(
            "[bold green]✓ Authentication successful![/bold green]\n\n"
            f"Token saved to: {settings.token_path}\n\n"
            "You can now use all home-assistant commands!",
            border_style="green"
        ))

    except CredentialsNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except AuthenticationError as e:
        console.print(f"[red]Authentication failed: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        logger.exception("Authentication failed")
        sys.exit(1)


@setup.command()
def check():
    """
    Check configuration and authentication status.

    Verifies that OAuth credentials are set up and valid, and that
    Claude API key is configured (if needed).
    """
    console.print(Panel.fit(
        "[bold blue]Home Assistant Configuration Check[/bold blue]",
        border_style="blue"
    ))

    # Check directories
    console.print(f"\n[bold]Configuration Directory:[/bold] {settings.CONFIG_DIR}")
    if settings.CONFIG_DIR.exists():
        console.print("  [green]✓ Exists[/green]")
    else:
        console.print("  [red]✗ Does not exist[/red]")

    # Check OAuth credentials
    console.print(f"\n[bold]OAuth Client Secret:[/bold] {settings.client_secret_path}")
    if settings.client_secret_path.exists():
        console.print("  [green]✓ Found[/green]")
    else:
        console.print("  [red]✗ Not found[/red]")
        console.print("  [yellow]Run: home-assistant setup auth[/yellow]")

    # Check token
    console.print(f"\n[bold]OAuth Token:[/bold] {settings.token_path}")
    if settings.token_path.exists():
        console.print("  [green]✓ Found[/green]")

        # Try to validate token
        try:
            auth = AuthHandler()
            creds = auth.get_credentials()
            if creds.valid:
                console.print("  [green]✓ Token is valid[/green]")
            else:
                console.print("  [yellow]⚠ Token may need refresh[/yellow]")
        except Exception as e:
            console.print(f"  [red]✗ Token validation failed: {e}[/red]")
    else:
        console.print("  [red]✗ Not found[/red]")
        console.print("  [yellow]Run: home-assistant setup auth[/yellow]")

    # Check Claude API key
    console.print(f"\n[bold]Claude API Key:[/bold]")
    if settings.CLAUDE_API_KEY:
        masked_key = settings.CLAUDE_API_KEY[:10] + "..." + settings.CLAUDE_API_KEY[-4:]
        console.print(f"  [green]✓ Configured ({masked_key})[/green]")
    else:
        console.print("  [yellow]⚠ Not configured[/yellow]")
        console.print("  [dim]Set HA_CLAUDE_API_KEY environment variable for AI features[/dim]")

    # Check Claude model
    console.print(f"\n[bold]Claude Model:[/bold] {settings.CLAUDE_MODEL}")

    console.print("\n[green]Configuration check complete![/green]\n")


@cli.command()
def version():
    """Show version information."""
    console.print(Panel.fit(
        "[bold]Home Assistant[/bold]\n"
        "Version: 0.1.0\n\n"
        "AI-powered personal assistant for Gmail and Google Calendar\n"
        "Built with Claude API and Google APIs",
        border_style="blue"
    ))


# Register command groups
cli.add_command(email)


def main():
    """Main entry point for the CLI."""
    try:
        cli(obj={})
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Fatal error: {e}[/red]")
        logger.exception("Fatal error in CLI")
        sys.exit(1)


if __name__ == "__main__":
    main()
