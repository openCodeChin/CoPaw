from __future__ import annotations

import hashlib
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

from pydantic import BaseModel, Field

from .models import (
    RefreshRequest,
    SessionRecord,
    TokenResponse,
    UserLogin,
    UserRecord,
    UserRegister,
    UserResponse,
    UserUpdate,
)
from .passwords import hash_password, verify_password


class _UsersFile(BaseModel):
    version: int = 1
    users: list[UserRecord] = Field(default_factory=list)


class _SessionsFile(BaseModel):
    version: int = 1
    sessions: list[SessionRecord] = Field(default_factory=list)


class AuthManager:
    def __init__(
        self,
        base_dir: Path,
        *,
        access_ttl_seconds: int = 3600,
        refresh_ttl_seconds: int = 30 * 24 * 3600,
    ) -> None:
        self._base_dir = base_dir.expanduser().resolve()
        self._users_path = self._base_dir / "users.json"
        self._sessions_path = self._base_dir / "sessions.json"
        self._lock = threading.Lock()
        self._access_ttl = timedelta(seconds=access_ttl_seconds)
        self._refresh_ttl = timedelta(seconds=refresh_ttl_seconds)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _read_json(self, path: Path) -> dict:
        if not path.exists():
            return {}
        if not path.is_file():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _atomic_write_json(self, path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        tmp_path.replace(path)

    def _load_users(self) -> _UsersFile:
        raw = self._read_json(self._users_path)
        if not raw:
            return _UsersFile()
        try:
            return _UsersFile.model_validate(raw)
        except Exception:
            return _UsersFile()

    def _save_users(self, users_file: _UsersFile) -> None:
        self._atomic_write_json(
            self._users_path,
            users_file.model_dump(mode="json"),
        )

    def _load_sessions(self) -> _SessionsFile:
        raw = self._read_json(self._sessions_path)
        if not raw:
            return _SessionsFile()
        try:
            return _SessionsFile.model_validate(raw)
        except Exception:
            return _SessionsFile()

    def _save_sessions(self, sessions_file: _SessionsFile) -> None:
        self._atomic_write_json(
            self._sessions_path,
            sessions_file.model_dump(mode="json"),
        )

    @staticmethod
    def _hash_token(token: str) -> str:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        return digest.hex()

    def register(self, data: UserRegister) -> UserResponse:
        email = (data.email or "").strip().lower()
        username = (data.username or "").strip()
        password = data.password or ""
        if not email or not username or not password:
            raise ValueError("email/username/password 不能为空")

        with self._lock:
            uf = self._load_users()
            if any(u.email.lower() == email for u in uf.users):
                raise ValueError("邮箱已注册")

            salt_b64, digest_b64 = hash_password(password)
            user = UserRecord(
                id=str(uuid4()),
                email=email,
                username=username,
                password_salt=salt_b64,
                password_hash=digest_b64,
                is_active=True,
                is_superuser=False,
            )
            uf.users.append(user)
            self._save_users(uf)
            return user.to_public()

    def login(
        self,
        data: UserLogin,
        *,
        ip_address: str = "",
    ) -> TokenResponse:
        email = (data.email or "").strip().lower()
        password = data.password or ""
        if not email or not password:
            raise ValueError("email/password 不能为空")

        with self._lock:
            uf = self._load_users()
            user = next((u for u in uf.users if u.email.lower() == email), None)
            if user is None or not user.is_active:
                raise ValueError("账号不存在或已停用")
            if not verify_password(password, user.password_salt, user.password_hash):
                raise ValueError("账号或密码错误")

            sf = self._load_sessions()
            now = self._now()
            access_token = secrets.token_urlsafe(32)
            refresh_token = secrets.token_urlsafe(48)
            access_expires_at = now + self._access_ttl
            refresh_expires_at = now + self._refresh_ttl

            session = SessionRecord(
                id=str(uuid4()),
                user_id=user.id,
                access_token=access_token,
                access_expires_at=access_expires_at,
                refresh_token_hash=self._hash_token(refresh_token),
                refresh_expires_at=refresh_expires_at,
                device_info=dict(data.device_info or {}),
                ip_address=ip_address or "",
                is_active=True,
                created_at=now,
            )
            sf.sessions.append(session)
            self._save_sessions(sf)

            user.last_login = now
            for i, u in enumerate(uf.users):
                if u.id == user.id:
                    uf.users[i] = user
                    break
            self._save_users(uf)

            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=int(self._access_ttl.total_seconds()),
            )

    def refresh(self, refresh_token: str) -> TokenResponse:
        token = (refresh_token or "").strip()
        if not token:
            raise ValueError("refresh_token 不能为空")

        token_hash = self._hash_token(token)
        with self._lock:
            sf = self._load_sessions()
            now = self._now()
            for i, s in enumerate(sf.sessions):
                if not s.is_active:
                    continue
                if s.refresh_token_hash != token_hash:
                    continue
                if s.refresh_expires_at <= now:
                    s.is_active = False
                    sf.sessions[i] = s
                    self._save_sessions(sf)
                    raise ValueError("refresh_token 已过期")

                new_access = secrets.token_urlsafe(32)
                new_refresh = secrets.token_urlsafe(48)
                s.access_token = new_access
                s.access_expires_at = now + self._access_ttl
                s.refresh_token_hash = self._hash_token(new_refresh)
                s.refresh_expires_at = now + self._refresh_ttl
                sf.sessions[i] = s
                self._save_sessions(sf)
                return TokenResponse(
                    access_token=new_access,
                    refresh_token=new_refresh,
                    expires_in=int(self._access_ttl.total_seconds()),
                )

        raise ValueError("refresh_token 无效")

    def revoke_access_token(self, access_token: str) -> bool:
        token = (access_token or "").strip()
        if not token:
            return False
        with self._lock:
            sf = self._load_sessions()
            changed = False
            for i, s in enumerate(sf.sessions):
                if s.is_active and s.access_token == token:
                    s.is_active = False
                    sf.sessions[i] = s
                    changed = True
                    break
            if changed:
                self._save_sessions(sf)
            return changed

    def authenticate_access_token(self, access_token: str) -> UserRecord | None:
        token = (access_token or "").strip()
        if not token:
            return None

        with self._lock:
            sf = self._load_sessions()
            now = self._now()
            session: SessionRecord | None = None
            for i, s in enumerate(sf.sessions):
                if not s.is_active:
                    continue
                if s.access_token != token:
                    continue
                if s.access_expires_at <= now:
                    s.is_active = False
                    sf.sessions[i] = s
                    self._save_sessions(sf)
                    return None
                session = s
                break

            if session is None:
                return None

            uf = self._load_users()
            user = next((u for u in uf.users if u.id == session.user_id), None)
            if user is None or not user.is_active:
                return None
            return user

    def update_user(self, user_id: str, patch: UserUpdate) -> UserResponse:
        uid = (user_id or "").strip()
        if not uid:
            raise ValueError("user_id 不能为空")

        with self._lock:
            uf = self._load_users()
            user = next((u for u in uf.users if u.id == uid), None)
            if user is None:
                raise ValueError("用户不存在")

            if patch.username is not None:
                username = patch.username.strip()
                if not username:
                    raise ValueError("username 不能为空")
                user.username = username
            if patch.avatar is not None:
                user.avatar = patch.avatar.strip()
            if patch.preferences is not None:
                user.preferences = dict(patch.preferences or {})

            for i, u in enumerate(uf.users):
                if u.id == uid:
                    uf.users[i] = user
                    break
            self._save_users(uf)
            return user.to_public()
