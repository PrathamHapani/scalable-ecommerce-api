from datetime import datetime, timedelta

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
import jwt
from sqlalchemy.orm import Session

from core import settings
from core.cache import blacklist_token, is_rate_limited, is_token_blacklisted
from core.db import create_db_session, get_db
from core.errors import CredentialException, ForbiddenRequest, InvalidRequest, RateLimitExceeded
from core.schema import RefreshTokenCreate, TokenData, Tokens
from crud import CRUDAuthUser, CRUDRefreshToken, get_crud_auth_user
from models.auth_user import AuthUser, RefreshToken
from schemas.base import Roles

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def encode_jwt(payload: dict, expiry_time: timedelta):
    data_to_encode = payload.copy()
    expiration_time = datetime.utcnow() + expiry_time
    data_to_encode.update({"exp": expiration_time})
    return jwt.encode(data_to_encode, settings.JWT_SECRET_KEY, settings.ALGORITHM)


def generate_access_token(user_id, user_agent, default_role):
    payload = {
        "user_id": user_id,
        "type": "access",
        "user_agent": user_agent,
        "default_role": default_role,
    }
    return encode_jwt(
        payload=payload,
        expiry_time=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRY_TIME),
    )


def generate_refresh_token(user_id, user_agent, default_role):
    payload = {
        "user_id": user_id,
        "type": "refresh",
        "user_agent": user_agent,
        "default_role": default_role,
    }
    return encode_jwt(
        payload=payload,
        expiry_time=timedelta(days=settings.REFRESH_TOKEN_EXPIRY_TIME),
    )


def generate_tokens(user_id, user_agent, default_role):
    return Tokens(
        access_token=generate_access_token(user_id, user_agent, default_role),
        refresh_token=generate_refresh_token(user_id, user_agent, default_role),
        default_role=default_role,
    )


def verify_access_token(token: str) -> TokenData:
    if is_token_blacklisted(token):
        raise InvalidRequest("User logged out")
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("user_id")
        user_agent = payload.get("user_agent")
        if not user_id:
            raise CredentialException("invalid token")
        return TokenData(user_id=user_id, user_agent=user_agent)
    except InvalidTokenError as exc:
        raise CredentialException("Invalid token") from exc


async def deactivate_token(token: str, auth_id: int):
    if is_token_blacklisted(token):
        raise InvalidRequest("Already Logged Out")
    verify_access_token(token)
    blacklist_token(
        token,
        expiry_seconds=settings.ACCESS_TOKEN_EXPIRY_TIME * 60,
    )
    db = create_db_session()
    try:
        crud_refresh_token = CRUDRefreshToken(db=db, model=RefreshToken)
        await crud_refresh_token.delete_by_auth_id(auth_id=auth_id)
    finally:
        db.close()


def get_current_auth_user(
    token=Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> AuthUser:
    token_data = verify_access_token(token)
    auth_user = db.query(AuthUser).filter(AuthUser.id == token_data.user_id).first()
    if not auth_user:
        raise CredentialException("User not found")
    return auth_user


def get_current_unverified_auth_user(
    token=Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> AuthUser:
    """Return the authenticated user without requiring email verification."""
    return get_current_auth_user(token=token, db=db)


def get_current_verified_vendor(
    token=Depends(oauth2_scheme),
    crud_auth_user: CRUDAuthUser = Depends(get_crud_auth_user),
) -> AuthUser:
    token_data = verify_access_token(token)
    auth_user = crud_auth_user.get_or_raise_exception(id=token_data.user_id)
    if auth_user.default_role != Roles.VENDOR:
        raise ForbiddenRequest("Customer cannot perform this action")
    if not auth_user.role_id:
        raise InvalidRequest(
            "Complete your registration by creating your vendor account"
        )
    return auth_user


def get_current_verified_customer(
    token=Depends(oauth2_scheme),
    crud_auth_user: CRUDAuthUser = Depends(get_crud_auth_user),
) -> AuthUser:
    token_data = verify_access_token(token)
    auth_user = crud_auth_user.get_or_raise_exception(id=token_data.user_id)
    if auth_user.default_role != Roles.CUSTOMER:
        raise ForbiddenRequest("Vendor cannot perform this action")
    if not auth_user.role_id:
        raise InvalidRequest(
            "Complete your registration by creating your customer account"
        )
    return auth_user


def get_current_superuser(
    current_user: AuthUser = Depends(get_current_auth_user),
) -> AuthUser:
    if not current_user.is_superuser:
        raise ForbiddenRequest("Admin access required")
    return current_user


def create_forget_password_token(auth_id, user_agent):
    return encode_jwt(
        payload={"user_id": auth_id, "user_agent": user_agent},
        expiry_time=timedelta(minutes=settings.FORGET_PASSWORD_EXPIRY_TIME),
    )


async def regenerate_tokens(token, user_agent, auth_id, default_role):
    db = create_db_session()
    try:
        crud_refresh_token = CRUDRefreshToken(db=db, model=RefreshToken)
        crud_refresh_token.check_if_refresh_token_exist(token)
        blacklist_token(
            token,
            expiry_seconds=settings.REFRESH_TOKEN_EXPIRY_TIME * 24 * 60 * 60,
        )
        await crud_refresh_token.delete_by_auth_id(auth_id=auth_id)

        tokens = generate_tokens(
            user_agent=user_agent, user_id=auth_id, default_role=default_role
        )
        token_obj = RefreshTokenCreate(
            auth_id=auth_id, refresh_token=tokens.refresh_token, user_agent=user_agent
        )
        await crud_refresh_token.create(token_obj)
        return tokens
    finally:
        db.close()


def enforce_rate_limit(request: Request, scope: str) -> None:
    if settings.ENVIRONMENT.lower() == "test":
        return
    client_host = request.client.host if request.client else "unknown"
    key = f"{scope}:{client_host}"
    if is_rate_limited(
        key,
        limit=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    ):
        raise RateLimitExceeded()
