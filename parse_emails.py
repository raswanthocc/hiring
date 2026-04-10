# parse_emails.py
import os
import re
import json
import email
import datetime
from pathlib import Path
from dotenv import load_dotenv
import imapclient

load_dotenv()

BASE_DIR = Path(__file__).parent
PROCESSED_FILE = BASE_DIR / "processed.json"
PRIORITY_FILE = BASE_DIR / "priority.md"
SUBJECT_FILTER = "AI Engineering Intern"
GMAIL_IMAP = "imap.gmail.com"
