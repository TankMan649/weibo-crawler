"""Beautiful CLI interface using Typer and Rich."""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from loguru import logger

from . import __version__
from .config import get_settings
from .exporters import (
    JSONExporter,
    CSVExporter,
    ExcelExporter,
    SQLiteExporter,
    ParquetExporter,
)
from .models import SearchParams, FilterType, SubFilterType
from .services import PostCrawlerService, UserCrawlerService
from .utils import setup_logger

app = typer.Typer(
    name="weibo-crawler",
    help="Modern async Weibo crawler with multi-format export support",
    add_completion=False,
)
console = Console()


def version_callback(value: bool):
    """Display version information."""
    if value:
        console.print(f"[bold blue]Weibo Crawler[/bold blue] version [green]{__version__}[/green]")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
):
    """Modern async Weibo crawler."""
    pass


@app.command()
def crawl_posts(
    query: str = typer.Argument(..., help="Search keyword or hashtag"),
    start_date: Optional[str] = typer.Option(
        None,
        "--start-date",
        "-s",
        help="Start date (YYYY-MM-DD)",
    ),
    end_date: Optional[str] = typer.Option(
        None,
        "--end-date",
        "-e",
        help="End date (YYYY-MM-DD)",
    ),
    filter_type: FilterType = typer.Option(
        FilterType.ALL,
        "--filter",
        "-f",
        help="Primary filter type",
    ),
    sub_filter: SubFilterType = typer.Option(
        SubFilterType.ALL,
        "--sub-filter",
        help="Secondary filter type",
    ),
    max_pages: int = typer.Option(
        50,
        "--max-pages",
        "-p",
        help="Maximum pages to crawl (1-50)",
        min=1,
        max=50,
    ),
    output: Optional[str] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (without extension)",
    ),
    formats: List[str] = typer.Option(
        ["json"],
        "--format",
        help="Export format(s): json, csv, excel, sqlite, parquet",
    ),
):
    """
    Crawl Weibo posts using advanced search.

    Example:
        weibo-crawler crawl-posts "中国" --start-date 2024-01-01 --end-date 2024-01-31 --format json --format csv
    """
    # Setup logger
    settings = get_settings()
    setup_logger(settings.log_level, settings.log_file)

    # Parse dates
    start_dt = None
    end_dt = None
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            console.print("[red]Invalid start date format. Use YYYY-MM-DD[/red]")
            raise typer.Exit(1)

    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            console.print("[red]Invalid end date format. Use YYYY-MM-DD[/red]")
            raise typer.Exit(1)

    # Create search parameters
    search_params = SearchParams(
        query=query,
        start_date=start_dt,
        end_date=end_dt,
        filter_type=filter_type,
        sub_filter_type=sub_filter,
        max_pages=max_pages,
    )

    # Display search info
    console.print(Panel.fit(
        f"[bold cyan]Crawling Weibo Posts[/bold cyan]\n\n"
        f"Query: [yellow]{query}[/yellow]\n"
        f"Date Range: {start_date or 'N/A'} to {end_date or 'N/A'}\n"
        f"Filter: {filter_type.value} / {sub_filter.value}\n"
        f"Max Pages: {max_pages}",
        title="[bold green]Search Configuration[/bold green]",
    ))

    # Run crawler
    posts = asyncio.run(_crawl_posts_async(search_params))

    if not posts:
        console.print("[yellow]No posts found![/yellow]")
        raise typer.Exit(0)

    # Display results table
    _display_posts_table(posts[:10])  # Show first 10

    # Export data
    output_base = output or f"weibo_posts_{query}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    asyncio.run(_export_posts(posts, output_base, formats, settings))

    console.print(f"\n[bold green]✓[/bold green] Successfully crawled {len(posts)} posts!")


@app.command()
def crawl_users(
    uids: List[str] = typer.Argument(..., help="User IDs to crawl"),
    output: Optional[str] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (without extension)",
    ),
    formats: List[str] = typer.Option(
        ["json"],
        "--format",
        help="Export format(s): json, csv, excel, sqlite, parquet",
    ),
):
    """
    Crawl Weibo user information.

    Example:
        weibo-crawler crawl-users 1234567890 9876543210 --format json --format csv
    """
    # Setup logger
    settings = get_settings()
    setup_logger(settings.log_level, settings.log_file)

    console.print(Panel.fit(
        f"[bold cyan]Crawling {len(uids)} Weibo Users[/bold cyan]",
        title="[bold green]User Crawler[/bold green]",
    ))

    # Run crawler
    users = asyncio.run(_crawl_users_async(uids))

    if not users:
        console.print("[yellow]No users found![/yellow]")
        raise typer.Exit(0)

    # Display results table
    _display_users_table(users[:10])  # Show first 10

    # Export data
    output_base = output or f"weibo_users_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    asyncio.run(_export_users(users, output_base, formats, settings))

    console.print(f"\n[bold green]✓[/bold green] Successfully crawled {len(users)} users!")


async def _crawl_posts_async(params: SearchParams):
    """Async wrapper for post crawling with progress bar."""
    settings = get_settings()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Crawling posts...", total=None)

        async with PostCrawlerService(settings) as service:
            posts = await service.crawl_posts(params)

        progress.update(task, completed=True, total=1)

    return posts


async def _crawl_users_async(uids: List[str]):
    """Async wrapper for user crawling with progress bar."""
    settings = get_settings()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Crawling users...", total=len(uids))

        async with UserCrawlerService(settings) as service:
            users = await service.get_users_info(uids)
            progress.update(task, completed=len(users))

    return users


async def _export_posts(posts, output_base: str, formats: List[str], settings):
    """Export posts to specified formats."""
    console.print("\n[bold cyan]Exporting data...[/bold cyan]")

    output_dir = settings.output_dir
    exporters = {
        "json": JSONExporter(output_dir / f"{output_base}.json"),
        "csv": CSVExporter(output_dir / f"{output_base}.csv"),
        "excel": ExcelExporter(output_dir / f"{output_base}.xlsx"),
        "sqlite": SQLiteExporter(output_dir / f"{output_base}.db"),
        "parquet": ParquetExporter(output_dir / f"{output_base}.parquet"),
    }

    for fmt in formats:
        fmt = fmt.lower()
        if fmt not in exporters:
            console.print(f"[yellow]Warning: Unknown format '{fmt}', skipping[/yellow]")
            continue

        exporter = exporters[fmt]
        await exporter.export_posts(posts)
        console.print(f"  [green]✓[/green] {fmt.upper()}: {exporter.output_path}")


async def _export_users(users, output_base: str, formats: List[str], settings):
    """Export users to specified formats."""
    console.print("\n[bold cyan]Exporting data...[/bold cyan]")

    output_dir = settings.output_dir
    exporters = {
        "json": JSONExporter(output_dir / f"{output_base}.json"),
        "csv": CSVExporter(output_dir / f"{output_base}.csv"),
        "excel": ExcelExporter(output_dir / f"{output_base}.xlsx"),
        "sqlite": SQLiteExporter(output_dir / f"{output_base}.db"),
        "parquet": ParquetExporter(output_dir / f"{output_base}.parquet"),
    }

    for fmt in formats:
        fmt = fmt.lower()
        if fmt not in exporters:
            console.print(f"[yellow]Warning: Unknown format '{fmt}', skipping[/yellow]")
            continue

        exporter = exporters[fmt]
        await exporter.export_users(users)
        console.print(f"  [green]✓[/green] {fmt.upper()}: {exporter.output_path}")


def _display_posts_table(posts):
    """Display posts in a beautiful table."""
    table = Table(title="\n[bold]Sample Posts (first 10)[/bold]", show_lines=True)

    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Username", style="magenta")
    table.add_column("Text", style="white", max_width=50)
    table.add_column("Likes", justify="right", style="green")
    table.add_column("Reposts", justify="right", style="yellow")
    table.add_column("Comments", justify="right", style="blue")

    for post in posts:
        text_preview = post.text[:47] + "..." if len(post.text) > 50 else post.text
        table.add_row(
            post.bid,
            post.username,
            text_preview,
            str(post.like_count),
            str(post.repost_count),
            str(post.comment_count),
        )

    console.print(table)


def _display_users_table(users):
    """Display users in a beautiful table."""
    table = Table(title="\n[bold]Sample Users (first 10)[/bold]", show_lines=True)

    table.add_column("UID", style="cyan", no_wrap=True)
    table.add_column("Username", style="magenta")
    table.add_column("Verified", style="yellow")
    table.add_column("Followers", justify="right", style="green")
    table.add_column("Posts", justify="right", style="blue")

    for user in users:
        verified = "✓" if user.verified else "✗"
        table.add_row(
            user.user_id,
            user.screen_name,
            verified,
            str(user.followers_count),
            str(user.statuses_count),
        )

    console.print(table)


if __name__ == "__main__":
    app()
