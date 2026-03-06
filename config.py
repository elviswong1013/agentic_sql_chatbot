"""Configuration settings for the Agentic SQL Chatbot."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/ecommerce.db")

# Agent Configuration
READ_ONLY_MODE = os.getenv("READ_ONLY_MODE", "false").lower() == "true"
MAX_ROWS = int(os.getenv("MAX_ROWS", "100"))

# Colors for CLI
COLORS = {
    "primary": "\033[38;2;30;58;95m",      # #1E3A5F
    "secondary": "\033[38;2;45;90;123m",   # #2D5A7B
    "accent": "\033[38;2;78;205;196m",     # #4ECDC4
    "user": "\033[38;2;59;130;246m",       # #3B82F6
    "assistant": "\033[38;2;16;185;129m", # #10B981
    "error": "\033[38;2;239;68;68m",       # #EF4444
    "background": "\033[38;2;15;23;42m",  # #0F172A
    "text": "\033[38;2;248;250;252m",      # #F8FAFC
    "reset": "\033[0m",
    "bold": "\033[1m",
    "italic": "\033[3m",
}


def colorize(text: str, color: str) -> str:
    """Add color to text."""
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def bold(text: str) -> str:
    """Make text bold."""
    return f"{COLORS['bold']}{text}{COLORS['reset']}"


def italic(text: str) -> str:
    """Make text italic."""
    return f"{COLORS['italic']}{text}{COLORS['reset']}"
