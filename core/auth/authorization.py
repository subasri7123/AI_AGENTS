import logging
from enum import Enum
from typing import List, Optional, Union, Dict, Any
from fastapi import Request, HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from config import settings
from core.auth.authentication import decode_token, auth_service, AuthenticationError, TokenExpiredError, InvalidTokenError

logger = logging.getLogger("OmniAgent.AuthZ")

class Role(str, Enum):
    ADMIN = "admin"
    ENGINEER = "engineer"
    OPERATOR = "operator"
    VIEWER = "viewer"

# Role hierarchy: higher roles inherit permissions of lower roles
ROLE_HIERARCHY = {
    Role.ADMIN: [Role.ADMIN, Role.ENGINEER, Role.OPERATOR, Role.VIEWER],
    Role.ENGINEER: [Role.ENGINEER, Role.VIEWER],
    Role.OPERATOR: [Role.OPERATOR, Role.VIEWER],
    Role.VIEWER: [Role.VIEWER]
}

# Fine-grained resource-action permission matrix
PERMISSIONS_MATRIX = {
    Role.ADMIN: {
        "*": ["*"]
    },
    Role.ENGINEER: {
        "projects": ["create", "read", "update", "delete"],
        "schematics": ["create", "read", "analyze"],
        "datasheets": ["create", "read", "search"],
        "knowledge": ["create", "read", "search"],
        "files": ["create", "read", "download", "delete"],
        "tools": ["execute", "read"],
        "agents": ["execute", "read"],
        "tasks": ["create", "read", "update"],
        "news": ["read", "sync"],
        "system": ["read"]
    },
    Role.OPERATOR: {
        "tasks": ["create", "read", "update", "delete"],
        "reminders": ["create", "read", "delete"],
        "finances": ["create", "read", "delete"],
        "approvals": ["read", "approve", "reject"],
        "files": ["read", "download"],
        "news": ["read"],
        "system": ["read"]
    },
    Role.VIEWER: {
        "projects": ["read"],
        "tasks": ["read"],
        "news": ["read"],
        "files": ["read"],
        "system": ["read"]
    }
}

class PermissionChecker:
    """Evaluates role-based and fine-grained resource permissions."""
    
    @staticmethod
    def has_role(user_role: str, target_role: Role) -> bool:
        """Checks if user_role satisfies target_role via hierarchy."""
        try:
            user_enum = Role(user_role.lower())
            return target_role in ROLE_HIERARCHY.get(user_enum, [])
        except ValueError:
            return False

    @staticmethod
    def check_permission(user: Dict[str, Any], resource: str, action: str) -> bool:
        """Checks if a user is permitted to perform action on resource."""
        user_role_str = user.get("role", "viewer").lower()
        try:
            user_role = Role(user_role_str)
        except ValueError:
            return False

        if user_role == Role.ADMIN:
            return True

        perms = PERMISSIONS_MATRIX.get(user_role, {})
        allowed_actions = perms.get(resource, [])
        return "*" in allowed_actions or action in allowed_actions

# Bearer token extractor
security_bearer = HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer),
    request: Request = None
) -> Dict[str, Any]:
    """
    Validates the bearer token or session cookie and returns user claims.
    If unauthenticated, raises HTTP 401.
    """
    token = None
    if credentials:
        token = credentials.credentials
    elif request and "authorization" in request.headers:
        auth_hdr = request.headers["authorization"]
        if auth_hdr.startswith("Bearer "):
            token = auth_hdr.replace("Bearer ", "").strip()
    elif request and "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        payload = decode_token(token)
    except TokenExpiredError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please refresh your session.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Check Redis revocation blacklist
    jti = payload.get("jti")
    if await auth_service.is_revoked(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return {
        "username": payload.get("sub"),
        "role": payload.get("role", "viewer"),
        "name": payload.get("name", ""),
        "email": payload.get("email", ""),
        "jti": jti
    }

async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer),
    request: Request = None
) -> Optional[Dict[str, Any]]:
    """Returns user claims if authenticated, or None if unauthenticated."""
    try:
        return await get_current_user(credentials, request)
    except HTTPException:
        return None

def require_role(allowed_roles: Union[Role, List[Role]]):
    """FastAPI Dependency factory enforcing role authorization."""
    if isinstance(allowed_roles, Role):
        allowed_roles = [allowed_roles]

    async def role_dependency(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = user.get("role", "viewer")
        is_authorized = any(PermissionChecker.has_role(user_role, req) for req in allowed_roles)
        if not is_authorized:
            logger.warning(f"Forbidden access: User '{user.get('username')}' with role '{user_role}' requires {allowed_roles}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Requires one of roles: {[r.value for r in allowed_roles]}"
            )
        return user

    return role_dependency

def verify_telegram_user(telegram_user_id: int) -> bool:
    """Verifies whether a Telegram user ID is authorized in the system."""
    allowed_ids_raw = getattr(settings, "TELEGRAM_ALLOWED_USER_IDS", None)
    if not allowed_ids_raw:
        # Default fallback to primary chat ID if set
        chat_id = getattr(settings, "TELEGRAM_CHAT_ID", None)
        if chat_id:
            try:
                return int(chat_id) == telegram_user_id
            except (ValueError, TypeError):
                pass
        return True  # If no filter configured, allow single owner
        
    allowed_ids = [int(x.strip()) for x in str(allowed_ids_raw).split(",") if x.strip().isdigit()]
    return telegram_user_id in allowed_ids
