import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Request, Response, status
from pydantic import BaseModel, Field

from core.auth.authentication import (
    auth_service, 
    AuthenticationError, 
    TokenExpiredError, 
    InvalidTokenError
)
from core.auth.authorization import get_current_user, get_optional_user
from core.security.prompt_guard import prompt_guard

logger = logging.getLogger("OmniAgent.Routes.Auth")

router = APIRouter(prefix="/api/auth", tags=["Authentication & Security"])

class LoginRequest(BaseModel):
    username: str = Field(...) 
    password: str = Field(...) 

class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None

class ScanPromptRequest(BaseModel):
    text: str = Field(...) 

@router.post("/login")
async def login(req: LoginRequest, response: Response):
    """
    Authenticates user with username & password, returns JWT tokens and user claims.
    """
    try:
        auth_data = await auth_service.login(req.username, req.password)
        
        # Set secure HTTP-only cookies for browser clients
        response.set_cookie(
            key="access_token",
            value=auth_data["access_token"],
            httponly=True,
            samesite="lax",
            max_age=auth_data["expires_in"],
            secure=False # set to True if strictly HTTPS
        )
        response.set_cookie(
            key="refresh_token",
            value=auth_data["refresh_token"],
            httponly=True,
            samesite="lax",
            max_age=7 * 86400,
            secure=False
        )
        
        logger.info(f"User '{req.username}' logged in successfully via API")
        return {
            "success": True,
            **auth_data
        }
    except AuthenticationError as e:
        logger.warning(f"Failed login attempt for username '{req.username}': {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"}
        )

@router.post("/refresh")
async def refresh_token(req: RefreshRequest, request: Request, response: Response):
    """
    Exchanges a valid refresh token for a newly signed access token.
    """
    token = req.refresh_token or request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refresh token required in body or cookie"
        )
        
    try:
        res = await auth_service.refresh(token)
        response.set_cookie(
            key="access_token",
            value=res["access_token"],
            httponly=True,
            samesite="lax",
            max_age=res["expires_in"],
            secure=False
        )
        return {
            "success": True,
            **res
        }
    except (TokenExpiredError, InvalidTokenError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

@router.post("/logout")
async def logout(request: Request, response: Response, user: dict = Depends(get_current_user)):
    """
    Revokes the current token session in Redis and clears browser cookies.
    """
    token = None
    auth_hdr = request.headers.get("authorization", "")
    if auth_hdr.startswith("Bearer "):
        token = auth_hdr.replace("Bearer ", "").strip()
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    if token:
        await auth_service.logout(token)

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    
    logger.info(f"User '{user.get('username')}' logged out")
    return {
        "success": True,
        "message": "Successfully logged out. Session revoked."
    }

@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    """
    Returns the authenticated user identity, role, and permissions.
    """
    return {
        "success": True,
        "user": user
    }

@router.post("/scan-prompt")
async def scan_prompt(req: ScanPromptRequest):
    """
    Inspects user input for prompt injection or jailbreak indicators.
    """
    scan_result = prompt_guard.scan_input(req.text)
    return {
        "success": True,
        "scan": scan_result.to_dict(),
        "sanitized_text": scan_result.sanitized_text
    }
