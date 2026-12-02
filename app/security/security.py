import hashlib
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

from app.config.jwt import settings

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummypass")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def verify_password(plain_pass, hash_pass):
    return password_hash.verify(plain_pass, hash_pass)


def get_password_hash(password):
    return password_hash.hash(password)


def create_access_token(data, expires: timedelta | None = None):

    to_encode = data.copy()
    to_encode.update({"type": "access"})

    if expires:
        expire = datetime.now(UTC) + expires
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRES_MINUTES
        )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def create_refresh_token(data):

    to_encode = data.copy()
    to_encode.update({"type": "refresh"})

    expire = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRES_DAYS)
    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def decode_password(token, expected_type):

    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )

        if expected_type and payload.get("type") != expected_type:
            raise jwt.InvalidTokenError(f"Expected: {expected_type}")
        return payload
    except jwt.InvalidTokenError:
        raise


def get_token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()
