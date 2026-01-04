# Home Assistant

AI-powered personal assistant for Gmail and Google Calendar automation, built with Claude API.

## Features

### Gmail Integration
- 📧 List and search emails
- ✉️ Send emails with attachments
- 🏷️ Manage labels and organize emails

### AI-Powered Email Analysis (Claude)
- 📦 **Extract shipping info**: Automatically find tracking numbers, carriers, and delivery dates
- 💰 **Extract billing info**: Pull invoice amounts, due dates, and vendor details
- 📅 **Find meetings**: Identify meeting invites with times, locations, and attendees
- ✈️ **Extract flight info**: Get airline, flight numbers, confirmation codes, and departure times
- 🏨 **Extract hotel info**: Pull hotel reservations with check-in/out dates and confirmation numbers
- ✅ **Extract action items**: Discover tasks and to-dos from emails
- 🗂️ **Smart categorization**: Automatically categorize emails by content

## Installation

### 1. Clone or navigate to the project

```bash
cd home_assistant
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -e .
```

This installs the `home-assistant` command globally in your virtual environment.

### 4. Set up Google OAuth credentials

#### Get OAuth Credentials from Google Cloud Console:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable the following APIs:
   - Gmail API
   - Google Calendar API (for future features)
4. Go to "Credentials" → "Create Credentials" → "OAuth client ID"
5. Select "Desktop app" as the application type
6. Download the JSON file
7. Save it as: `~/.home_assistant/credentials/client_secret.json`

Or use the interactive setup script:

```bash
python scripts/setup_credentials.py
```

### 5. Authenticate with Google

```bash
home-assistant setup auth
```

This will open a browser window. Sign in and grant permissions.

### 6. (Optional) Set up Claude API for AI features

Get your API key from [Anthropic Console](https://console.anthropic.com/)

Add to your `.env` file or set environment variable:

```bash
export HA_CLAUDE_API_KEY=sk-ant-your-key-here
```

Or create a `.env` file in the project root:

```bash
cp .env.example .env
# Edit .env and add your Claude API key
```

### 7. Verify setup

```bash
home-assistant setup check
```

## Usage

### Email Commands

#### List unread emails

```bash
home-assistant email list-unread
```

Filter by sender:

```bash
home-assistant email list-unread --sender amazon.com
```

#### Search emails

```bash
home-assistant email search "subject:invoice"
home-assistant email search "from:github.com is:unread"
```

#### Send an email

```bash
home-assistant email send
# You'll be prompted for recipient, subject, and body
```

With attachments:

```bash
home-assistant email send --attach /path/to/file.pdf
```

### AI-Powered Analysis (Requires Claude API)

#### Extract shipping/tracking information

```bash
home-assistant email analyze --type shipping
```

Filter by sender:

```bash
home-assistant email analyze --type shipping --sender amazon.com
```

#### Extract billing information

```bash
home-assistant email analyze --type billing --unread-only
```

#### Find meetings

```bash
home-assistant email analyze --type meeting
```

#### Extract action items

```bash
home-assistant email analyze --type action_items
```

#### Extract flight information

```bash
home-assistant email analyze --type flight
```

Filter by airline:

```bash
home-assistant email analyze --type flight --sender united.com
```

#### Extract hotel reservations

```bash
home-assistant email analyze --type hotel
```

Filter by booking site:

```bash
home-assistant email analyze --type hotel --sender booking.com
```

#### Smart categorization

Automatically categorize unread emails:

```bash
home-assistant email categorize
```

### Global Options

#### Verbose output (debugging)

```bash
home-assistant --verbose email list-unread
```

#### Custom configuration directory

```bash
home-assistant --config-dir /custom/path email list-unread
```

## Configuration

### Environment Variables

All configuration can be set via environment variables with the `HA_` prefix:

```bash
# Claude API (required for AI features)
HA_CLAUDE_API_KEY=sk-ant-your-key-here
HA_CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Logging
HA_LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR

# Paths (optional)
HA_CONFIG_DIR=/custom/path/.home_assistant
HA_MAX_EMAIL_RESULTS=100
```

### Configuration Files

- **OAuth Credentials**: `~/.home_assistant/credentials/client_secret.json`
- **OAuth Token**: `~/.home_assistant/credentials/token.pickle`
- **Log File**: `~/.home_assistant/app.log`
- **Environment**: `.env` file in project root

## Project Structure

```
home_assistant/
├── config/              # Configuration and settings
├── src/home_assistant/
│   ├── core/           # Authentication, exceptions, logging
│   ├── services/       # API clients (Gmail, Claude)
│   ├── business_logic/ # High-level operations
│   ├── interfaces/     # CLI interface
│   └── utils/          # Utilities
├── tests/              # Unit and integration tests
└── scripts/            # Setup and utility scripts
```

## Architecture

The application follows a layered architecture:

```
CLI Interface → Business Logic → Services → Core
```

- **Core**: Authentication, configuration, error handling
- **Services**: Direct API wrappers (Gmail, Claude)
- **Business Logic**: High-level operations combining services
- **CLI Interface**: User-facing commands

This modular design makes it easy to:
- Add new interfaces (web dashboard, background service)
- Add new services (Slack, Calendar, etc.)
- Test components independently

## Development

### Running tests

```bash
pytest
```

With coverage:

```bash
pytest --cov=src/home_assistant --cov-report=html
```

### Code formatting

```bash
black src/ tests/
flake8 src/ tests/
```

### Type checking

```bash
mypy src/
```

## Troubleshooting

### "OAuth credentials not found"

Make sure `client_secret.json` is in the correct location:
- Default: `~/.home_assistant/credentials/client_secret.json`
- Or run: `python scripts/setup_credentials.py`

### "Token expired"

Re-authenticate:

```bash
home-assistant setup auth
```

### "Claude API key not found"

For AI features, you need to set the Claude API key:

```bash
export HA_CLAUDE_API_KEY=sk-ant-your-key-here
```

Or add it to `.env` file.

### Check configuration

```bash
home-assistant setup check
```

## Future Features

The following features are planned:

- **Google Calendar Integration**: Create, update, and manage events
- **Background Service**: Run periodic tasks automatically
- **Web Dashboard**: Visual interface for managing emails and calendar
- **More AI Features**:
  - Email summarization
  - Smart reply suggestions
  - Spam detection
  - Priority inbox

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
