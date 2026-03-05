#!/usr/bin/env python3
"""
Check API connections for Dental AI Receptionist
"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.integrations import RingCentralHandler, MetaHandler, NexHealthHandler
from loguru import logger

async def check_all_apis():
    """Check all API connections"""
    logger.info("Checking API connections...")

    # Initialize handlers
    ringcentral = RingCentralHandler()
    meta = MetaHandler()
    nexhealth = NexHealthHandler()

    # Check each service
    results = {
        "RingCentral": await ringcentral.check_connection(),
        "Meta (FB/IG)": await meta.check_connection(),
        "NexHealth": await nexhealth.check_connection(),
    }

    # Display results
    print("\\nAPI Connection Status:")
    print("-" * 40)
    for service, status in results.items():
        status_emoji = "✅" if status else "❌"
        print(f"{status_emoji} {service}: {'Connected' if status else 'Not Connected'}")

    # Check for missing credentials
    print("\\nCredential Status:")
    print("-" * 40)

    credentials = {
        "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY")),
        "RINGCENTRAL_CLIENT_ID": bool(os.getenv("RINGCENTRAL_CLIENT_ID")),
        "RINGCENTRAL_CLIENT_SECRET": bool(os.getenv("RINGCENTRAL_CLIENT_SECRET")),
        "NEXHEALTH_API_KEY": bool(os.getenv("NEXHEALTH_API_KEY")),
        "META_PAGE_ACCESS_TOKEN": bool(os.getenv("META_PAGE_ACCESS_TOKEN")),
        "META_WEBHOOK_VERIFY_TOKEN": bool(os.getenv("META_WEBHOOK_VERIFY_TOKEN")),
    }

    for cred, is_set in credentials.items():
        status_emoji = "✅" if is_set else "⚠️"
        print(f"{status_emoji} {cred}: {'Set' if is_set else 'Missing'}")

    # Overall status
    all_connected = all(results.values())
    all_credentials = all(credentials.values())

    print("\\nOverall Status:")
    print("-" * 40)
    if all_connected and all_credentials:
        print("✅ All systems operational")
    elif not all_credentials:
        print("⚠️  Some credentials missing - set them in environment")
    else:
        print("❌ Some services not connected")

    return all_connected

if __name__ == "__main__":
    success = asyncio.run(check_all_apis())
    sys.exit(0 if success else 1)