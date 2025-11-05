"""SQLite exporter."""

from pathlib import Path
from typing import List

import aiosqlite
import pandas as pd
from loguru import logger

from ..models import WeiboPost, WeiboUser
from .base import BaseExporter


class SQLiteExporter(BaseExporter):
    """Export data to SQLite database."""

    def __init__(self, output_path: Path):
        """
        Initialize SQLite exporter.

        Args:
            output_path: Path to output SQLite database file
        """
        if output_path.suffix not in [".db", ".sqlite", ".sqlite3"]:
            output_path = output_path.with_suffix(".db")
        super().__init__(output_path)

    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export posts to SQLite.

        Args:
            posts: List of WeiboPost objects
        """
        data = [post.to_dict() for post in posts]
        df = pd.DataFrame(data)

        async with aiosqlite.connect(self.output_path) as db:
            # Create table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    bid TEXT,
                    user_id TEXT,
                    username TEXT,
                    published_at TEXT,
                    text TEXT,
                    repost_count INTEGER,
                    comment_count INTEGER,
                    like_count INTEGER,
                    url TEXT
                )
            """)

            # Insert data
            for _, row in df.iterrows():
                await db.execute(
                    """
                    INSERT OR REPLACE INTO posts
                    (id, bid, user_id, username, published_at, text,
                     repost_count, comment_count, like_count, url)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    tuple(row),
                )

            await db.commit()

        logger.info(f"Exported {len(posts)} posts to {self.output_path}")

    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export users to SQLite.

        Args:
            users: List of WeiboUser objects
        """
        data = [user.to_dict() for user in users]
        df = pd.DataFrame(data)

        async with aiosqlite.connect(self.output_path) as db:
            # Create table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    screen_name TEXT,
                    verified INTEGER,
                    verified_reason TEXT,
                    followers_count INTEGER,
                    statuses_count INTEGER,
                    gender TEXT,
                    location TEXT,
                    birthday TEXT,
                    created_at TEXT,
                    description TEXT,
                    ip_location TEXT
                )
            """)

            # Insert data
            for _, row in df.iterrows():
                await db.execute(
                    """
                    INSERT OR REPLACE INTO users
                    (user_id, screen_name, verified, verified_reason,
                     followers_count, statuses_count, gender, location,
                     birthday, created_at, description, ip_location)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    tuple(row),
                )

            await db.commit()

        logger.info(f"Exported {len(users)} users to {self.output_path}")
