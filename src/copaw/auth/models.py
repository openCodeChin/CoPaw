from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    email: str
    username: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str
    device_info: Dict[str, Any] = Field(default_factory=dict)


class UserUpdate(BaseModel):
    username: Optional[str] = None
    avatar: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    is_active: bool = True
    is_superuser: bool = False
    avatar: str = ""
    preferences: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    last_login: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str


class UserRecord(BaseModel):
    id: str
    email: str
    username: str
    password_salt: str
    password_hash: str
    is_active: bool = True
    is_superuser: bool = False
    avatar: str = ""
    preferences: Dict[str, Any] = Field(default_factory=dict)
    permissions: Dict[str, bool] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    last_login: Optional[datetime] = None

    def to_public(self) -> UserResponse:
        return UserResponse(
            id=self.id,
            email=self.email,
            username=self.username,
            is_active=self.is_active,
            is_superuser=self.is_superuser,
            avatar=self.avatar,
            preferences=dict(self.preferences or {}),
            created_at=self.created_at,
            last_login=self.last_login,
        )


class SessionRecord(BaseModel):
    id: str
    user_id: str
    access_token: str
    access_expires_at: datetime
    refresh_token_hash: str
    refresh_expires_at: datetime
    device_info: Dict[str, Any] = Field(default_factory=dict)
    ip_address: str = ""
    is_active: bool = True
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
