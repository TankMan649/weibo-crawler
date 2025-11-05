"""Weibo user data models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class UserBasicInfo(BaseModel):
    """Basic user information from profile API."""

    user_id: str = Field(..., description="User ID")
    screen_name: str = Field("", description="Display name/username")
    verified: bool = Field(False, description="Verification status")
    verified_reason: str = Field("", description="Verification reason/organization")
    followers_count: int = Field(0, ge=0, description="Number of followers")
    statuses_count: int = Field(0, ge=0, description="Total post count")
    gender: str = Field("", description="Gender (m/f/n)")
    location: str = Field("", description="User-set location")


class UserDetailInfo(BaseModel):
    """Detailed user information from detail API."""

    birthday: Optional[str] = Field(None, description="Birthday")
    created_at: Optional[datetime] = Field(None, description="Account creation date")
    description: str = Field("", description="User biography/description")
    ip_location: str = Field("", description="IP-based location")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}


class WeiboUser(BaseModel):
    """Complete Weibo user data model."""

    user_id: str = Field(..., description="User ID")
    screen_name: str = Field("", description="Display name/username")
    verified: bool = Field(False, description="Verification status")
    verified_reason: str = Field("", description="Verification reason/organization")
    followers_count: int = Field(0, ge=0, description="Number of followers")
    statuses_count: int = Field(0, ge=0, description="Total post count")
    gender: str = Field("", description="Gender (m/f/n)")
    location: str = Field("", description="User-set location")
    birthday: Optional[str] = Field(None, description="Birthday")
    created_at: Optional[datetime] = Field(None, description="Account creation date")
    description: str = Field("", description="User biography/description")
    ip_location: str = Field("", description="IP-based location")

    @classmethod
    def from_api_responses(
        cls, basic_info: UserBasicInfo, detail_info: Optional[UserDetailInfo] = None
    ) -> "WeiboUser":
        """Create WeiboUser from API responses."""
        data = basic_info.model_dump()
        if detail_info:
            data.update(detail_info.model_dump())
        return cls(**data)

    def to_dict(self) -> dict:
        """Convert to dictionary with formatted datetime."""
        data = self.model_dump()
        if self.created_at:
            data["created_at"] = self.created_at.isoformat()
        return data

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}
