"""Base exporter interface."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Union

from ..models import WeiboPost, WeiboUser


class BaseExporter(ABC):
    """Base class for data exporters."""

    def __init__(self, output_path: Path):
        """
        Initialize exporter.

        Args:
            output_path: Path to output file
        """
        self.output_path = output_path
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export Weibo posts.

        Args:
            posts: List of WeiboPost objects
        """
        pass

    @abstractmethod
    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export Weibo users.

        Args:
            users: List of WeiboUser objects
        """
        pass

    def _get_file_extension(self) -> str:
        """Get the expected file extension for this exporter."""
        return self.output_path.suffix
