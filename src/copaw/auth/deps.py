from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .manager import AuthManager
from .models import UserRecord


_bearer = HTTPBearer(auto_error=False)


def get_auth_manager(request: Request) -> AuthManager:
    mgr = getattr(request.app.state, "auth_manager", None)
    if mgr is None:
        raise HTTPException(status_code=503, detail="auth manager not initialized")
    return mgr


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    manager: AuthManager = Depends(get_auth_manager),
) -> UserRecord:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = manager.authenticate_access_token(credentials.credentials)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


class PermissionChecker:
    def __init__(self, required_permissions: list[str]) -> None:
        self.required_permissions = list(required_permissions or [])

    def __call__(self, current_user: UserRecord = Depends(get_current_user)) -> None:
        if current_user.is_superuser:
            return
        perms = dict(current_user.permissions or {})
        for perm in self.required_permissions:
            if not perms.get(perm, False):
                raise HTTPException(status_code=403, detail=f"缺少权限: {perm}")
