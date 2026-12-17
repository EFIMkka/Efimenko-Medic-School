from __future__ import annotations

import argparse
import asyncio
import getpass

from sqlalchemy import select

from .database import SessionFactory, create_tables
from .models import Account
from .security import hash_password


async def set_password(username: str) -> None:
    await create_tables()
    async with SessionFactory() as db:
        account = await db.scalar(select(Account).where(Account.username == username.lower()))
        if account is None:
            raise SystemExit(f"Account {username!r} does not exist.")
        password = getpass.getpass("New password (at least 12 characters): ")
        confirmation = getpass.getpass("Confirm password: ")
        if len(password) < 12:
            raise SystemExit("Password must contain at least 12 characters.")
        if password != confirmation:
            raise SystemExit("Passwords do not match.")
        account.password_hash = hash_password(password)
        await db.commit()
        print(f"Password updated for {account.username}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Medical School administration commands.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    password_parser = subparsers.add_parser("set-password", help="Set an account password.")
    password_parser.add_argument("username")
    args = parser.parse_args()
    if args.command == "set-password":
        asyncio.run(set_password(args.username))


if __name__ == "__main__":
    main()
