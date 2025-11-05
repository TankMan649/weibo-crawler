"""Weibo post data models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class FilterType(str, Enum):
    """Primary filter types for Weibo search."""

    ALL = "all"
    HOT = "hot"
    ORIGINAL = "original"
    VERIFIED = "verified"
    MEDIA = "media"
    OPINION = "opinion"

    def to_value(self) -> int:
        """Convert filter type to API value."""
        mapping = {
            self.ALL: 0,
            self.HOT: 1,
            self.ORIGINAL: 2,
            self.VERIFIED: 3,
            self.MEDIA: 4,
            self.OPINION: 5,
        }
        return mapping[self]


class SubFilterType(str, Enum):
    """Secondary filter types for Weibo search."""

    ALL = "all"
    WITH_PICTURES = "pictures"
    WITH_VIDEO = "video"
    WITH_MUSIC = "music"
    WITH_LINKS = "links"

    def to_value(self) -> int:
        """Convert sub-filter type to API value."""
        mapping = {
            self.ALL: 0,
            self.WITH_PICTURES: 1,
            self.WITH_VIDEO: 2,
            self.WITH_MUSIC: 3,
            self.WITH_LINKS: 4,
        }
        return mapping[self]


class SearchParams(BaseModel):
    """Parameters for Weibo post search."""

    query: str = Field(..., description="Search keyword or hashtag")
    start_date: Optional[datetime] = Field(None, description="Start date for search")
    end_date: Optional[datetime] = Field(None, description="End date for search")
    filter_type: FilterType = Field(
        FilterType.ALL, description="Primary filter type"
    )
    sub_filter_type: SubFilterType = Field(
        SubFilterType.ALL, description="Secondary filter type"
    )
    max_pages: int = Field(50, ge=1, le=50, description="Maximum pages to crawl")

    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Validate that end_date is after start_date."""
        if v and info.data.get("start_date") and v < info.data["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v

    def get_timescope(self) -> Optional[str]:
        """Get timescope string for API."""
        if not self.start_date or not self.end_date:
            return None
        start = self.start_date.strftime("%Y-%m-%d-%H")
        end = self.end_date.strftime("%Y-%m-%d-%H")
        return f"{start}:{end}"


class WeiboPost(BaseModel):
    """Weibo post data model."""

    id: str = Field(..., description="Numeric post ID")
    bid: str = Field(..., description="Base62-encoded post ID")
    user_id: str = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    published_at: Optional[datetime] = Field(None, description="Publication timestamp")
    text: str = Field("", description="Post text content")
    repost_count: int = Field(0, ge=0, description="Number of reposts")
    comment_count: int = Field(0, ge=0, description="Number of comments")
    like_count: int = Field(0, ge=0, description="Number of likes")
    url: str = Field("", description="Post URL")

    @property
    def weibo_url(self) -> str:
        """Generate Weibo URL from user_id and bid."""
        return f"https://weibo.com/{self.user_id}/{self.bid}"

    def to_dict(self) -> dict:
        """Convert to dictionary with formatted datetime."""
        data = self.model_dump()
        if self.published_at:
            data["published_at"] = self.published_at.isoformat()
        return data

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}
