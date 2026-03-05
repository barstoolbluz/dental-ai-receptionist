#!/usr/bin/env python3
"""
Initialize database for Dental AI Receptionist
"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import db, Base, engine
from loguru import logger

async def init_database():
    """Initialize database schema and seed data"""
    try:
        logger.info("Initializing database...")

        # Create all tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database tables created successfully")

        # Could add seed data here if needed
        logger.info("Database initialization complete")

        return True

    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        return False

if __name__ == "__main__":
    # Run initialization
    success = asyncio.run(init_database())
    sys.exit(0 if success else 1)