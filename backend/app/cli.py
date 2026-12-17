from __future__ import annotations

import argparse
import asyncio
import getpass
import re

from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from .database import SessionFactory, create_tables
from .models import Account
from .security import hash_password


async def create_admin(username: str, full_name: str, password: str, confirmation: str) -> None:
    normalized_username = username.strip().lower()
    normalized_name = full_name.strip()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", normalized_username):
        raise SystemExit("Username must be 3–32 letters, digits, dots, underscores or hyphens.")
    if not normalized_name or len(normalized_name) > 120:
        raise SystemExit("Full name must contain 1–120 characters.")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    await create_tables()
    async with SessionFactory() as db:
        if await db.scalar(select(Account.id).where(Account.username == normalized_username)):
            raise SystemExit(f"Account {normalized_username!r} already exists.")
        db.add(
            Account(
                username=normalized_username,
                password_hash=hash_password(password),
                full_name=normalized_name,
                is_admin=True,
                is_active=True,
            )
        )
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise SystemExit(f"Account {normalized_username!r} already exists.") from exc
    print(f"Administrator account {normalized_username!r} created.")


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
    create_parser = subparsers.add_parser("create-admin", help="Create an administrator account.")
    create_parser.add_argument("username")
    create_parser.add_argument("full_name")
    password_parser = subparsers.add_parser("set-password", help="Set an account password.")
    password_parser.add_argument("username")
    args = parser.parse_args()
    if args.command == "create-admin":
        password = getpass.getpass("New password (at least 12 characters): ")
        confirmation = getpass.getpass("Confirm password: ")
        asyncio.run(create_admin(args.username, args.full_name, password, confirmation))
    elif args.command == "set-password":
        asyncio.run(set_password(args.username))


if __name__ == "__main__":
    main()
