"""User profile business logic service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserProfile
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest


def _get_or_create_profile(db: Session, user: User) -> UserProfile:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def get_profile(db: Session, user: User) -> ProfileResponse:
    """Return merged user + profile data for the authenticated user."""
    profile = _get_or_create_profile(db, user)
    return ProfileResponse(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        target_role=profile.target_role,
        experience_level=profile.experience_level,
        bio=profile.bio,
        primary_skills=profile.primary_skills,
        linkedin_url=profile.linkedin_url,
        github_url=profile.github_url,
        updated_at=profile.updated_at,
    )


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> ProfileResponse:
    """Update authenticated user's profile and display name."""
    profile = _get_or_create_profile(db, user)
    user.full_name = payload.full_name
    profile.target_role = payload.target_role.strip() if payload.target_role else None
    profile.experience_level = payload.experience_level.strip() if payload.experience_level else None
    profile.bio = payload.bio.strip() if payload.bio else None
    profile.primary_skills = payload.primary_skills.strip() if payload.primary_skills else None
    profile.linkedin_url = payload.linkedin_url
    profile.github_url = payload.github_url

    db.add(user)
    db.add(profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return get_profile(db, user)
