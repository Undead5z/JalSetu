"""Explicitly promote an already bound verified Supabase subject."""
import argparse
from uuid import UUID
from app.db.session import SessionLocal
from app.models.entities import UserProfile
p=argparse.ArgumentParser(); p.add_argument("--subject", required=True); args=p.parse_args()
UUID(args.subject)  # Supabase user IDs are UUIDs; reject arbitrary identifiers.
db=SessionLocal(); profile=db.query(UserProfile).filter(UserProfile.auth_subject==args.subject).one_or_none()
if profile is None: raise SystemExit("No profile is bound to this subject. Sign in once first, then retry.")
profile.role="admin"; db.commit(); print(f"Promoted verified subject {args.subject} to admin.")
