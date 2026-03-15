from __future__ import annotations

from pathlib import Path

import pytest

from copaw.auth.manager import AuthManager
from copaw.auth.models import UserLogin, UserRegister, UserUpdate


def test_register_login_and_me(tmp_path: Path):
    mgr = AuthManager(tmp_path)
    user = mgr.register(
        UserRegister(email="a@example.com", username="alice", password="pw"),
    )
    assert user.email == "a@example.com"

    tokens = mgr.login(UserLogin(email="a@example.com", password="pw"))
    assert tokens.access_token
    assert tokens.refresh_token
    assert tokens.expires_in > 0

    current = mgr.authenticate_access_token(tokens.access_token)
    assert current is not None
    assert current.email == "a@example.com"

    updated = mgr.update_user(current.id, UserUpdate(username="alice2"))
    assert updated.username == "alice2"


def test_refresh_rotates_tokens(tmp_path: Path):
    mgr = AuthManager(tmp_path, access_ttl_seconds=10, refresh_ttl_seconds=100)
    mgr.register(
        UserRegister(email="b@example.com", username="bob", password="pw"),
    )
    tokens1 = mgr.login(UserLogin(email="b@example.com", password="pw"))
    tokens2 = mgr.refresh(tokens1.refresh_token)
    assert tokens2.access_token != tokens1.access_token
    assert tokens2.refresh_token != tokens1.refresh_token
    assert mgr.authenticate_access_token(tokens1.access_token) is None
    assert mgr.authenticate_access_token(tokens2.access_token) is not None


def test_logout_revokes_access(tmp_path: Path):
    mgr = AuthManager(tmp_path)
    mgr.register(
        UserRegister(email="c@example.com", username="cat", password="pw"),
    )
    tokens = mgr.login(UserLogin(email="c@example.com", password="pw"))
    assert mgr.authenticate_access_token(tokens.access_token) is not None
    assert mgr.revoke_access_token(tokens.access_token) is True
    assert mgr.authenticate_access_token(tokens.access_token) is None
