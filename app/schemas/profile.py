"""User profile Pydantic schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


ALLOWED_EXPERIENCE_LEVELS = {"Fresher / Student", "Junior (0-2 yrs)", "Mid-Level (2-5 yrs)", "Senior (5+ yrs)"}


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    full_name: str
    email: EmailStr
    target_role: Optional[str] = None
    experience_level: Optional[str] = None
    bio: Optional[str] = None
    primary_skills: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    target_role: Optional[str] = Field(default=None, max_length=100)
    experience_level: Optional[str] = Field(default=None, max_length=50)
    bio: Optional[str] = Field(default=None, max_length=1000)
    primary_skills: Optional[str] = Field(default=None, max_length=500)
    linkedin_url: Optional[str] = Field(default=None, max_length=255)
    github_url: Optional[str] = Field(default=None, max_length=255)

    @field_validator("linkedin_url", "github_url")
    @classmethod
    def validate_optional_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        return cleaned

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned
