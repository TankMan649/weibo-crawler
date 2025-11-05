"""Data models for Weibo crawler."""

from .post import WeiboPost, SearchParams, FilterType, SubFilterType
from .user import WeiboUser, UserBasicInfo, UserDetailInfo

__all__ = [
    "WeiboPost",
    "SearchParams",
    "FilterType",
    "SubFilterType",
    "WeiboUser",
    "UserBasicInfo",
    "UserDetailInfo",
]
