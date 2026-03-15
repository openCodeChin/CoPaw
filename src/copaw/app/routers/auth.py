# -*- coding: utf-8 -*-
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ...auth.deps import get_current_user
from ...auth.manager import AuthManager
from ...auth.models import (
    RefreshRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    UserUpdate,
    UserRecord,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_bearer = HTTPBearer(auto_error=False)


def get_auth_manager(request: Request) -> AuthManager:
    mgr = getattr(request.app.state, "auth_manager", None)
    if mgr is None:
        raise HTTPException(status_code=503, detail="auth manager not initialized")
    return mgr


@router.post("/register", response_model=UserResponse, summary="Register user")
async def register(
    body: UserRegister,
    manager: AuthManager = Depends(get_auth_manager),
) -> UserResponse:
    try:
        return manager.register(body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/login", response_model=TokenResponse, summary="Login user")
async def login(
    request: Request,
    body: UserLogin,
    manager: AuthManager = Depends(get_auth_manager),
) -> TokenResponse:
    try:
        ip = request.client.host if request.client else ""
        return manager.login(body, ip_address=ip)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/refresh", response_model=TokenResponse, summary="Refresh token")
async def refresh_token(
    body: RefreshRequest = Body(...),
    manager: AuthManager = Depends(get_auth_manager),
) -> TokenResponse:
    try:
        return manager.refresh(body.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/logout", response_model=dict, summary="Logout user")
async def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    current_user: UserRecord = Depends(get_current_user),
    manager: AuthManager = Depends(get_auth_manager),
) -> dict:
    _ = current_user
    token = credentials.credentials if credentials else ""
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    manager.revoke_access_token(token)
    return {"success": True}


@router.get("/me", response_model=UserResponse, summary="Get current user")
async def me(
    current_user: UserRecord = Depends(get_current_user),
) -> UserResponse:
    return current_user.to_public()


@router.put("/me", response_model=UserResponse, summary="Update current user")
async def update_me(
    patch: UserUpdate,
    current_user: UserRecord = Depends(get_current_user),
    manager: AuthManager = Depends(get_auth_manager),
) -> UserResponse:
    try:
        return manager.update_user(current_user.id, patch)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


__all__ = ["router"]
