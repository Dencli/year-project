import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

router = APIRouter(tags=['auth'])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/token')


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal['bearer'] = 'bearer'


def auth_settings() -> tuple[str, str, str]:
    username = os.getenv('AUTH_USERNAME')
    password = os.getenv('AUTH_PASSWORD')
    secret = os.getenv('JWT_SECRET')
    if not username or not password or not secret:
        raise HTTPException(status_code=503, detail='JWT settings are missing')
    if len(secret.encode()) < 32:
        raise HTTPException(status_code=503, detail='JWT secret is too short')
    return username, password, secret


def require_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    username, _, secret = auth_settings()
    try:
        data = jwt.decode(
            token, secret, algorithms=['HS256'], options={'require': ['sub', 'exp']}
        )
        if data.get('sub') == username:
            return username
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(
        status_code=401, detail='Invalid token', headers={'WWW-Authenticate': 'Bearer'}
    )


@router.post(
    '/auth/token',
    response_model=TokenResponse,
    responses={
        401: {'description': 'неверный логин или пароль'},
        503: {'description': 'не заданы настройки JWT'},
    },
)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> TokenResponse:
    username, password, secret = auth_settings()
    valid_username = secrets.compare_digest(form.username.encode(), username.encode())
    valid_password = secrets.compare_digest(form.password.encode(), password.encode())
    if not valid_username or not valid_password:
        raise HTTPException(
            status_code=401,
            detail='Invalid credentials',
            headers={'WWW-Authenticate': 'Bearer'},
        )

    token = jwt.encode(
        {'sub': username, 'exp': datetime.now(UTC) + timedelta(hours=1)},
        secret,
        algorithm='HS256',
    )
    return TokenResponse(access_token=token)
