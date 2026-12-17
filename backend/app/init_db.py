from __future__ import annotations

import asyncio

from .database import close_database, create_tables


async def initialize() -> None:
    await create_tables()
    await close_database()


if __name__ == "__main__":
    asyncio.run(initialize())
