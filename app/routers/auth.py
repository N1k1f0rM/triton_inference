from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.jwt import settings
from app.db.session import get_db
from app.models.tokens import RefreshToken
from app.models.users import User
from app.schemas.user import UserCreate
from app.security.security import (
    DUMMY_HASH,
    create_access_token,
    create_refresh_token,
    decode_password,
    get_password_hash,
    get_token_hash,
    oauth2_scheme,
    verify_password,
)

auth = APIRouter(prefix="/auth", tags=["auth"])


async def authenticate_user(db: AsyncSession, email: str, password: str):

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        verify_password(password, DUMMY_HASH)
        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user


@auth.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):

    result = await db.execute(select(User).where(User.email == user_in.email))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User exists"
        )

    hash_pass = get_password_hash(user_in.password)

    new_user = User(email=user_in.email, hashed_password=hash_pass)

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user


@auth.post("/login")
async def login(
    from_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)
):

    user = await authenticate_user(db, from_data.username, from_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect auth"
        )

    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "email": user.email}
    )

    token_hash = get_token_hash(refresh_token)
    expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRES_DAYS)

    db_token = RefreshToken(
        user_id=user.id, token_hash=token_hash, expires_at=expires_at, revoked=False
    )

    db.add(db_token)
    await db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@auth.post("/refresh")
async def refresh(
    refresh_token: str = Body(..., embed=True), db: AsyncSession = Depends(get_db)
):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_password(refresh_token, expected_type="refresh")
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception from None

    token_hash = get_token_hash(refresh_token)
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked == False,  # noqa: E712
            RefreshToken.expires_at > datetime.now(UTC),
        )
    )
    db_token = result.scalar_one_or_none()

    if not db_token:
        raise credentials_exception

    db_token.revoked = True

    new_access_token = create_access_token(data={"sub": user_id})
    new_refresh_token = create_refresh_token(data={"sub": user_id})

    new_hash = get_token_hash(new_refresh_token)
    new_expires = datetime.now(UTC) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRES_DAYS
    )

    new_db_token = RefreshToken(
        user_id=int(user_id),
        token_hash=new_hash,
        expires_at=new_expires,
        revoked=False,
    )

    db.add(new_db_token)
    await db.commit()

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@auth.post("/logout")
async def logout(
    refresh_token: str = Body(..., embed=True),
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
):

    try:
        decode_password(token, expected_type="access")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid access token") from None

    token_hash = get_token_hash(refresh_token)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )

    db_token = result.scalar_one_or_none()
    if db_token:
        db_token.revoked = True
        await db.commit()
    else:
        pass

    return {"detail": "Logged out"}
