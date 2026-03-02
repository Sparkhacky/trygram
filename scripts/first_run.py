#!/usr/bin/env python3
"""Interactive first-run script: authenticates with Telegram and initialises the database.

Usage:
    python scripts/first_run.py
"""

import asyncio
import os
import sys

# Allow running from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv

load_dotenv()

from tg_osint.database import init_db
from tg_osint.scraper import TelegramScraper


async def main() -> None:
    print("=" * 60)
    print("  TG-OSINT First Run Setup")
    print("=" * 60)

    # Check credentials
    api_id = os.getenv("TG_API_ID")
    api_hash = os.getenv("TG_API_HASH")

    if not api_id or not api_hash:
        print("\n[ERROR] TG_API_ID and TG_API_HASH must be set in .env")
        print("Get them at: https://my.telegram.org → API Development Tools")
        sys.exit(1)

    # Init database
    print("\n[1/2] Initialising database...")
    await init_db()
    print("      Database tables created.")

    # Authenticate with Telegram
    print("\n[2/2] Authenticating with Telegram...")
    print("      You may be asked for a verification code sent to your phone.")
    async with TelegramScraper() as scraper:
        me = await scraper._client.get_me()
        print(f"\n      Logged in as: {me.first_name} (@{me.username})")

    print("\n" + "=" * 60)
    print("  Setup complete! You can now start the API:")
    print("  uvicorn tg_osint.api.main:app --reload")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
