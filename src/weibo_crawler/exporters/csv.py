"""CSV exporter."""

from pathlib import Path
from typing import List

import pandas as pd
from loguru import logger

from ..models import WeiboPost, WeiboUser
from .base import BaseExporter


class CSVExporter(BaseExporter):
    """Export data to CSV format."""

    def __init__(self, output_path: Path):
        """
        Initialize CSV exporter.

        Args:
            output_path: Path to output CSV file
        """
        if output_path.suffix != ".csv":
            output_path = output_path.with_suffix(".csv")
        super().__init__(output_path)

    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export posts to CSV.

        Args:
            posts: List of WeiboPost objects
        """
        data = [post.to_dict() for post in posts]
        df = pd.DataFrame(data)

        df.to_csv(self.output_path, index=False, encoding="utf-8-sig")
        logger.info(f"Exported {len(posts)} posts to {self.output_path}")

    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export users to CSV.

        Args:
            users: List of WeiboUser objects
        """
        data = [user.to_dict() for user in users]
        df = pd.DataFrame(data)

        df.to_csv(self.output_path, index=False, encoding="utf-8-sig")
        logger.info(f"Exported {len(users)} users to {self.output_path}")
