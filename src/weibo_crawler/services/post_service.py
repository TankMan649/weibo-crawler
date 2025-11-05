"""Weibo post crawler service."""

import asyncio
import re
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from loguru import logger

from ..config import Settings
from ..models import WeiboPost, SearchParams
from ..utils import AsyncHTTPClient


class PostCrawlerService:
    """Service for crawling Weibo posts using advanced search."""

    ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    BASE_URL = "https://s.weibo.com/weibo"

    def __init__(self, settings: Settings):
        """
        Initialize post crawler service.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.http_client = AsyncHTTPClient(settings)

    async def __aenter__(self):
        """Async context manager entry."""
        await self.http_client.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.http_client.close()

    @staticmethod
    def _base62_encode(num: int, alphabet: str = ALPHABET) -> str:
        """Encode a number in Base62."""
        if num == 0:
            return alphabet[0]
        arr = []
        base = len(alphabet)
        while num:
            rem = num % base
            num = num // base
            arr.append(alphabet[rem])
        arr.reverse()
        return "".join(arr)

    @classmethod
    def mid_to_bid(cls, mid: int) -> str:
        """
        Convert numeric Weibo ID (mid) to Base62 BID.

        Args:
            mid: Numeric Weibo post ID

        Returns:
            Base62-encoded BID
        """
        midint = str(mid)[::-1]
        size = len(midint) // 7 + (1 if len(midint) % 7 else 0)
        result = []
        for i in range(size):
            s = midint[i * 7 : (i + 1) * 7][::-1]
            s = cls._base62_encode(int(s))
            if i < size - 1 and len(s) < 4:
                s = "0" * (4 - len(s)) + s
            result.append(s)
        result.reverse()
        return "".join(result)

    def _build_search_url(self, params: SearchParams, page: int = 1) -> str:
        """
        Build search URL with parameters.

        Args:
            params: Search parameters
            page: Page number

        Returns:
            Formatted search URL
        """
        query_params = {
            "q": quote(params.query),
            "typeall": 1,
            "suball": 1,
            "timescope": f"custom:{params.get_timescope()}" if params.get_timescope() else None,
            "Refer": "g",
            "page": page,
        }

        # Add filter types if not 'all'
        if params.filter_type.to_value() > 0:
            query_params["xsort"] = params.filter_type.to_value()
        if params.sub_filter_type.to_value() > 0:
            query_params["hpsort"] = params.sub_filter_type.to_value()

        # Build URL
        url_parts = [f"{self.BASE_URL}?"]
        for key, value in query_params.items():
            if value is not None:
                url_parts.append(f"{key}={value}&")

        return "".join(url_parts).rstrip("&")

    async def _get_total_pages(self, params: SearchParams) -> int:
        """
        Get total number of pages for search results.

        Args:
            params: Search parameters

        Returns:
            Total number of pages (max 50)
        """
        url = self._build_search_url(params, page=1)
        try:
            html = await self.http_client.get_text(url)
            soup = BeautifulSoup(html, "lxml")

            # Find page numbers
            pages = soup.select(".s-scroll")
            if not pages:
                logger.debug("Only one page of results found")
                return 1

            page_text = str(pages[0])
            page_matches = re.findall(r"第\d+页", page_text, re.S)
            total_pages = len(page_matches) if page_matches else 1

            logger.info(f"Found {total_pages} pages of results")
            return min(total_pages, params.max_pages)

        except Exception as e:
            logger.error(f"Error getting total pages: {e}")
            return 1

    def _parse_posts_from_html(self, html: str) -> List[WeiboPost]:
        """
        Parse Weibo posts from HTML content.

        Args:
            html: HTML content from search page

        Returns:
            List of parsed WeiboPost objects
        """
        posts = []
        soup = BeautifulSoup(html, "lxml")

        # Extract blog list
        blogs_container = soup.select("#pl_feedlist_index > div:nth-child(2)")
        if not blogs_container:
            logger.warning("No posts container found in HTML")
            return posts

        blog_html = str(blogs_container[0])
        blog_elements = re.findall(
            r"<!--card-wrap-->(.*?)<!--/card-wrap-->", blog_html, re.S
        )

        if not blog_elements:
            logger.warning("No post elements found")
            return posts

        logger.debug(f"Found {len(blog_elements)} posts on page")

        # Parse each post
        for i in range(1, len(blog_elements) + 1):
            try:
                post = self._parse_single_post(soup, i)
                if post:
                    posts.append(post)
            except Exception as e:
                logger.error(f"Error parsing post {i}: {e}")
                continue

        return posts

    def _parse_single_post(self, soup: BeautifulSoup, index: int) -> Optional[WeiboPost]:
        """
        Parse a single post from soup.

        Args:
            soup: BeautifulSoup object
            index: Post index (1-based)

        Returns:
            WeiboPost object or None if parsing fails
        """
        try:
            # CSS selectors vary for first post
            if index == 1:
                base_selector = "#pl_feedlist_index > div:nth-child(2) > div:nth-child(1)"
            else:
                base_selector = f"div.card-wrap:nth-child({index})"

            # Extract post ID
            blog_id_elem = soup.select(base_selector)
            if not blog_id_elem:
                return None

            blog_id_html = str(blog_id_elem[0])
            mid_match = re.findall(
                r'<div action-type="feed_list_item" class="card-wrap" mid="(\d+)"',
                blog_id_html,
            )
            if not mid_match:
                return None

            mid = mid_match[0]
            bid = self.mid_to_bid(int(mid))

            # Extract user info
            user_selector = f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > div:nth-child(2) > a:nth-child(1)" if index == 1 else f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > div:nth-child(2) > a:nth-child(1)"
            user_elem = soup.select(user_selector)
            user_html = str(user_elem[0]) if user_elem else ""

            uid_match = re.findall(r'href="//weibo.com/(\d+)\?', user_html)
            username_match = re.findall(r'nick-name="(.*?)"', user_html)

            uid = uid_match[0] if uid_match else ""
            username = username_match[0] if username_match else ""

            # Extract time
            time_selector = f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > div:nth-child(2) > a:nth-child(1)" if index == 1 else f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > div:nth-child(2) > a:nth-child(1)"
            time_elem = soup.select(time_selector)
            time_html = str(time_elem[0]) if time_elem else ""
            time_match = re.findall(r"<a href=.*?>(.*?)</a>", time_html, re.S)
            time_str = time_match[0].strip() if time_match else ""

            # Extract text
            text_selector = f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > p:nth-child(3)" if index == 1 else f"{base_selector} > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > p:nth-child(3)"
            text_elem = soup.select(text_selector)
            text_html = str(text_elem[0]) if text_elem else ""
            text_match = re.findall(r'<p class="txt".*?>(.*?)</p>', text_html, re.S)
            text = text_match[0].strip().strip("\u200b") if text_match else ""

            # Extract engagement metrics
            stats_base = f"{base_selector} > div:nth-child(1) > div:nth-child(2) > ul:nth-child(1)"

            # Repost count
            repost_elem = soup.select(f"{stats_base} > li:nth-child(1) > a:nth-child(1)")
            repost_count = self._extract_count(str(repost_elem[0]) if repost_elem else "", "转发")

            # Comment count
            comment_elem = soup.select(f"{stats_base} > li:nth-child(2) > a:nth-child(1)")
            comment_count = self._extract_count(str(comment_elem[0]) if comment_elem else "", "评论")

            # Like count
            like_elem = soup.select(
                f"{stats_base} > li:nth-child(3) > a:nth-child(1) > button:nth-child(1) > span:nth-child(2)"
            )
            like_count = self._extract_count(str(like_elem[0]) if like_elem else "", "赞")

            return WeiboPost(
                id=mid,
                bid=bid,
                user_id=uid,
                username=username,
                published_at=None,  # Time parsing can be complex, leaving as None for now
                text=text,
                repost_count=repost_count,
                comment_count=comment_count,
                like_count=like_count,
                url=f"https://weibo.com/{uid}/{bid}",
            )

        except Exception as e:
            logger.error(f"Error parsing post at index {index}: {e}")
            return None

    def _extract_count(self, html: str, keyword: str) -> int:
        """Extract count from HTML, handling cases where count is not displayed."""
        match = re.findall(rf"</span> (.*?)</a>", html, re.S)
        if not match:
            return 0

        count_str = match[0].strip()
        if count_str == keyword:  # No count shown means 0
            return 0

        try:
            return int(count_str)
        except ValueError:
            return 0

    async def crawl_posts(self, params: SearchParams) -> List[WeiboPost]:
        """
        Crawl Weibo posts based on search parameters.

        Args:
            params: Search parameters

        Returns:
            List of WeiboPost objects
        """
        logger.info(f"Starting crawl for query: '{params.query}'")

        # Get total pages
        total_pages = await self._get_total_pages(params)
        logger.info(f"Will crawl {total_pages} pages")

        # Crawl pages concurrently
        tasks = []
        for page in range(1, total_pages + 1):
            tasks.append(self._crawl_page(params, page))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten results
        all_posts = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error in page crawl: {result}")
                continue
            all_posts.extend(result)

        logger.info(f"Crawled {len(all_posts)} total posts")
        return all_posts

    async def _crawl_page(self, params: SearchParams, page: int) -> List[WeiboPost]:
        """
        Crawl a single page of results.

        Args:
            params: Search parameters
            page: Page number

        Returns:
            List of posts from this page
        """
        url = self._build_search_url(params, page)
        logger.debug(f"Crawling page {page}")

        try:
            html = await self.http_client.get_text(url)
            posts = self._parse_posts_from_html(html)
            logger.info(f"Page {page}: extracted {len(posts)} posts")
            return posts
        except Exception as e:
            logger.error(f"Error crawling page {page}: {e}")
            return []
