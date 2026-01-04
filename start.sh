#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Run flight analysis command
home-assistant email analyze --type flight --filter "newer_than:1d AND is:unread AND (from:kevinlin@gmail.com OR from:obscureas@gmail.com)" --add-to-calendar
