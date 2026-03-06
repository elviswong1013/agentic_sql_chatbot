"""Database schema module."""
# Re-export from database module for convenience
from database import DatabaseManager, create_sample_database

__all__ = ["DatabaseManager", "create_sample_database"]
