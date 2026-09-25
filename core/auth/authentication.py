import time
import uuid
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
import bcrypt

from config import settings
from core.redis_client import redis_client

logger = logging.getLogger("OmniAgent.Auth")

JWT_ALGORITHM = "HS256"
DEFAULT_ACCESS_EXPIRE_MINUTES = 60 * 24  # 24 hours
DEFAULT_REFRESH_EXPIRE_DAYS = 7          # 7 days

class AuthenticationError(Exception):
    pass

class TokenExpiredError(AuthenticationError):
    pass

class InvalidTokenError(AuthenticationError):
    pass

def hash_password(password: str) -> str:
    """Hashes a plaintext password using bcrypt with a generated salt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception as e:
        logger.warning(f"Password verification error: {e}")
        return False

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token with JTI and expiration."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=DEFAULT_ACCESS_EXPIRE_MINUTES)
    
    jti = str(uuid.uuid4())
    to_encode.update({
        "exp": expire,
        "iat": now,
        "jti": jti,
        "token_type": "access"
    })
    
    secret = settings.SECRET_KEY or "omniagent-master-jwt-secret-key-2026"
    return jwt.encode(to_encode, secret, algorithm=JWT_ALGORITHM)

def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT refresh token."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(days=DEFAULT_REFRESH_EXPIRE_DAYS)
        
    jti = str(uuid.uuid4())
    to_encode.update({
        "exp": expire,
        "iat": now,
        "jti": jti,
        "token_type": "refresh"
    })
    
    secret = settings.SECRET_KEY or "omniagent-master-jwt-secret-key-2026"
    return jwt.encode(to_encode, secret, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> Dict[str, Any]:
    """Decodes and verifies a JWT token. Raises TokenExpiredError or InvalidTokenError."""
    secret = settings.SECRET_KEY or "omniagent-master-jwt-secret-key-2026"
    try:
        payload = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Token signature has expired")
    except (jwt.InvalidTokenError, Exception) as e:
        raise InvalidTokenError(f"Invalid token: {str(e)}")

class AuthService:
    """Enterprise authentication service managing users, tokens, and revocations."""
    
    def __init__(self):
        # Default system superuser
        self.default_user = {
            "username": getattr(settings, "ADMIN_USERNAME", "gowtham"),
            # Pre-hashed default password 'OmniAgentDevPassword!2026'
            "password_hash": hash_password(getattr(settings, "ADMIN_PASSWORD", "OmniAgentDevPassword!2026")),
            "role": "admin",
            "full_name": getattr(settings, "USER_NAME", "Gowtham"),
            "email": "gowtham@omniagent.local"
        }

    async def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Validates credentials against configured users."""
        if username.lower() == self.default_user["username"].lower():
            if verify_password(password, self.default_user["password_hash"]):
                return {
                    "username": self.default_user["username"],
                    "role": self.default_user["role"],
                    "full_name": self.default_user["full_name"],
                    "email": self.default_user["email"]
                }
        return None

    async def login(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticates user and returns access + refresh tokens."""
        user = await self.authenticate_user(username, password)
        if not user:
            raise AuthenticationError("Invalid username or password")
            
        claims = {
            "sub": user["username"],
            "role": user["role"],
            "name": user["full_name"],
            "email": user["email"]
        }
        
        access_token = create_access_token(claims)
        refresh_token = create_refresh_token(claims)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": DEFAULT_ACCESS_EXPIRE_MINUTES * 60,
            "user": user
        }

    async def refresh(self, refresh_token_str: str) -> Dict[str, Any]:
        """Validates refresh token and issues fresh access token."""
        payload = decode_token(refresh_token_str)
        if payload.get("token_type") != "refresh":
            raise InvalidTokenError("Expected refresh token")
            
        # Check revocation
        if await self.is_revoked(payload.get("jti")):
            raise InvalidTokenError("Refresh token has been revoked")
            
        username = payload.get("sub")
        claims = {
            "sub": username,
            "role": payload.get("role", "admin"),
            "name": payload.get("name", username),
            "email": payload.get("email", "")
        }
        
        new_access_token = create_access_token(claims)
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": DEFAULT_ACCESS_EXPIRE_MINUTES * 60
        }

    async def logout(self, token_str: str) -> bool:
        """Revokes token by saving JTI to Redis blacklist until expiration."""
        try:
            payload = decode_token(token_str)
            jti = payload.get("jti")
            exp = payload.get("exp")
            if not jti:
                return False
                
            now = datetime.now(timezone.utc).timestamp()
            ttl = max(1, int(exp - now)) if exp else 3600
            
            await redis_client.set(f"blacklist:{jti}", "1", expire_seconds=ttl)
            logger.info(f"Token JTI {jti} revoked with TTL {ttl}s")
            return True
        except Exception as e:
            logger.warning(f"Error during token revocation: {e}")
            return False

    async def is_revoked(self, jti: Optional[str]) -> bool:
        """Checks if a token's JTI is in the Redis revocation blacklist."""
        if not jti:
            return False
        try:
            val = await redis_client.get(f"blacklist:{jti}")
            return val is not None
        except Exception as e:
            logger.warning(f"Redis blacklist check error: {e}")
        return False

# Global singleton
auth_service = AuthService()
