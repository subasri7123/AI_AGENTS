# ==============================================================================
# OmniAgent File Storage API Routes
# ==============================================================================
import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, Response
from core.storage.file_manager import file_manager

logger = logging.getLogger("OmniAgent.API.Files")

router = APIRouter(prefix="/api/files", tags=["Files"])

@router.get("")
async def list_files(
    user_id: Optional[str] = Query(None),
    project_name: Optional[str] = Query(None),
    mime_type: Optional[str] = Query(None),
    limit: int = Query(100, le=500)
):
    """List stored files with optional filters."""
    try:
        files = await file_manager.list_files(
            user_id=user_id,
            project_name=project_name,
            mime_type=mime_type,
            limit=limit
        )
        return {"success": True, "files": files, "count": len(files)}
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    project_name: Optional[str] = Form(None),
    user_id: str = Form("user")
):
    """Securely upload a file to cloud/local storage."""
    try:
        content = await file.read()
        res = await file_manager.upload(
            file_bytes=content,
            filename=file.filename or "uploaded_file",
            user_id=user_id,
            project_name=project_name,
            mime_type=file.content_type
        )
        return {"success": True, "file": res}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"File upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{file_id}")
async def get_file_metadata(file_id: int):
    """Retrieve metadata for a stored file."""
    meta = await file_manager.get_metadata(file_id)
    if not meta:
        raise HTTPException(status_code=404, detail="File not found")
    return {"success": True, "file": meta}

@router.get("/{file_id}/download")
async def download_file(file_id: int, user_id: Optional[str] = Query(None)):
    """Download stored file bytes."""
    try:
        data, meta = await file_manager.download(file_id, user_id=user_id)
        return Response(
            content=data,
            media_type=meta.get("mime_type", "application/octet-stream"),
            headers={
                "Content-Disposition": f'attachment; filename="{meta["filename"]}"'
            }
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    except PermissionError as pe:
        raise HTTPException(status_code=403, detail=str(pe))
    except Exception as e:
        logger.error(f"Download failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    user_id: str = Query("user"),
    approved: bool = Query(False)
):
    """Delete a stored file. Destructive actions require HITL approval."""
    try:
        res = await file_manager.delete(file_id=file_id, user_id=user_id, approved=approved)
        if res.get("status") == "approval_required":
            return {"success": False, "approval_required": True, **res}
        return {"success": True, **res}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
