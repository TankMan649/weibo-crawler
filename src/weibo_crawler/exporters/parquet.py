"""Parquet exporter for efficient big data storage."""

from pathlib import Path
from typing import List

import pandas as pd
from loguru import logger

from ..models import WeiboPost, WeiboUser
from .base import BaseExporter


class ParquetExporter(BaseExporter):
    """Export data to Parquet format (efficient columnar storage)."""

    def __init__(self, output_path: Path):
        """
        Initialize Parquet exporter.

        Args:
            output_path: Path to output Parquet file
        """
        if output_path.suffix != ".parquet":
            output_path = output_path.with_suffix(".parquet")
        super().__init__(output_path)

    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export posts to Parquet.

        Args:
            posts: List of WeiboPost objects
        """
        data = [post.to_dict() for post in posts]
        df = pd.DataFrame(data)

        df.to_parquet(
            self.output_path,
            engine="pyarrow",
            compression="snappy",
            index=False,
        )

        logger.info(f"Exported {len(posts)} posts to {self.output_path}")

    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export users to Parquet.

        Args:
            users: List of WeiboUser objects
        """
        data = [user.to_dict() for user in users]
        df = pd.DataFrame(data)

        df.to_parquet(
            self.output_path,
            engine="pyarrow",
            compression="snappy",
            index=False,
        )

        logger.info(f"Exported {len(users)} users to {self.output_path}")
