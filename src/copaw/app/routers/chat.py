# -*- coding: utf-8 -*-
"""Chat-related endpoints for the web console."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from ...constant import WORKING_DIR

router = APIRouter(prefix="/chat", tags=["chat"])

_UPLOAD_ROOT = WORKING_DIR / "media" / "uploads"
_MAX_UPLOAD_BYTES = 50 * 1024 * 1024


def _safe_filename(name: str) -> str:
    raw = (name or "").strip()
    raw = os.path.basename(raw)
    raw = raw.replace("\\", "_").replace("/", "_")
    raw = "".join(c for c in raw if c.isalnum() or c in ("-", "_", ".", " "))
    raw = raw.strip(" .")
    return raw or "file"


def _find_uploaded_path(file_id: str) -> Optional[Path]:
    try:
        for p in _UPLOAD_ROOT.glob(f"{file_id}_*"):
            if p.is_file():
                return p
    except Exception:
        return None
    return None


@router.post("/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    workspace_id: str = Form("default"),
) -> dict:
    _UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    file_id = str(uuid.uuid4())

    original_name = _safe_filename(file.filename or "file")
    target_path = _UPLOAD_ROOT / f"{file_id}_{original_name}"

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > _MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large")

    target_path.write_bytes(content)

    base_url = str(request.base_url).rstrip("/")
    url = f"{base_url}/api/chat/files/{file_id}"
    return {
        "file_id": file_id,
        "filename": original_name,
        "size": len(content),
        "content_type": file.content_type,
        "workspace_id": workspace_id,
        "url": url,
    }


@router.get("/files/{file_id}")
async def get_file(file_id: str) -> FileResponse:
    p = _find_uploaded_path(file_id)
    if p is None:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(p))

