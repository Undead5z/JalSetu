"""Optional Supabase bearer-token verification; roles are always assigned server-side."""
from dataclasses import dataclass
import httpx
from fastapi import Depends, Header, HTTPException
from app.core.config import get_settings
from app.models.entities import UserProfile
from app.db.session import get_db


@dataclass(frozen=True)
class AuthenticatedUser:
    subject: str
    email: str
    role: str


def auth_is_configured() -> bool:
    settings = get_settings()
    return bool(settings.supabase_url and settings.supabase_anon_key)


def require_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    settings = get_settings()
    if not auth_is_configured():
        raise HTTPException(503, detail={"code": "auth_not_configured", "message": "Configure JALSETU_SUPABASE_URL and JALSETU_SUPABASE_ANON_KEY."})
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, detail={"code": "authentication_required", "message": "A valid session is required."})
    try:
        response = httpx.get(f"{settings.supabase_url}/auth/v1/user", headers={"Authorization": authorization, "apikey": settings.supabase_anon_key}, timeout=10)
        response.raise_for_status(); identity = response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(401, detail={"code": "invalid_session", "message": "The session could not be verified."})
    email = identity.get("email")
    if not email or not identity.get("id"):
        raise HTTPException(401, detail={"code": "invalid_session", "message": "The identity response was incomplete."})
    db = next(get_db())
    subject = identity["id"]
    profile = db.query(UserProfile).filter(UserProfile.auth_subject == subject).one_or_none()
    # Never associate an existing email-only profile automatically: email addresses are mutable.
    if profile is None:
        profile = UserProfile(auth_subject=subject, email=email, display_name=identity.get("user_metadata", {}).get("display_name"), role="user")
        db.add(profile)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(409, detail={"code": "profile_email_conflict", "message": "An existing legacy profile must be securely provisioned before it can be linked."})
    if not profile.is_active:
        raise HTTPException(403, detail={"code": "account_inactive", "message": "This account is inactive."})
    return AuthenticatedUser(subject=subject, email=email, role=profile.role)


def require_admin(user: AuthenticatedUser = Depends(require_user)) -> AuthenticatedUser:
    if user.role != "admin":
        raise HTTPException(403, detail={"code": "admin_required", "message": "Administrative role required."})
    return user
