"""Excel exporter."""

from pathlib import Path
from typing import List

import pandas as pd
from loguru import logger

from ..models import WeiboPost, WeiboUser
from .base import BaseExporter


class ExcelExporter(BaseExporter):
    """Export data to Excel format."""

    def __init__(self, output_path: Path):
        """
        Initialize Excel exporter.

        Args:
            output_path: Path to output Excel file
        """
        if output_path.suffix not in [".xlsx", ".xls"]:
            output_path = output_path.with_suffix(".xlsx")
        super().__init__(output_path)

    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export posts to Excel.

        Args:
            posts: List of WeiboPost objects
        """
        data = [post.to_dict() for post in posts]
        df = pd.DataFrame(data)

        with pd.ExcelWriter(self.output_path, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Posts")

        logger.info(f"Exported {len(posts)} posts to {self.output_path}")

    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export users to Excel.

        Args:
            users: List of WeiboUser objects
        """
        data = [user.to_dict() for user in users]
        df = pd.DataFrame(data)

        with pd.ExcelWriter(self.output_path, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Users")

        logger.info(f"Exported {len(users)} users to {self.output_path}")
