from __future__ import annotations

import hmac

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_db
from .models import Account


async def require_csrf(request: Request) -> None:
    expected = request.session.get("csrf_token")
    supplied = request.headers.get("x-csrf-token")
    if not expected or not supplied or not hmac.compare_digest(expected, supplied):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or missing CSRF token.")


async def current_account(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Account:
    account_id = request.session.get("account_id")
    if not isinstance(account_id, int):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue.")
    account = await db.get(Account, account_id)
    if account is None or not account.is_active:
        request.session.clear()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue.")
    return account


async def optional_account(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Account | None:
    account_id = request.session.get("account_id")
    if not isinstance(account_id, int):
        return None
    account = await db.get(Account, account_id)
    if account is None or not account.is_active:
        request.session.clear()
        return None
    return account


async def administrator(
    account: Account = Depends(current_account),
) -> Account:
    if not account.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")
    return account
