# 🚀 Modern Weibo Crawler

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A **production-ready**, **async**, **modern** Weibo crawler with multi-format export support, beautiful CLI, and comprehensive data extraction capabilities.

## ✨ Features

### 🎯 Core Capabilities
- **Async/Await Architecture**: Blazing fast concurrent crawling with `httpx` and `asyncio`
- **Advanced Search**: Full support for Weibo's advanced search with filters
- **Multi-Format Export**: JSON, CSV, Excel, SQLite, Parquet - all in one tool
- **Rate Limiting**: Smart rate limiting with token bucket algorithm
- **Retry Logic**: Automatic retry with exponential backoff on failures
- **Type Safety**: Full Pydantic v2 models with validation

### 🎨 Developer Experience
- **Beautiful CLI**: Rich terminal UI with progress bars, tables, and colors
- **Modern Python**: Python 3.10+ with type hints everywhere
- **Configuration**: Environment-based config with `.env` support
- **Logging**: Comprehensive logging with `loguru`
- **Docker Ready**: Complete Docker and docker-compose support

### 📊 Data Extraction

**Post Data:**
- Post ID (numeric + Base62 BID)
- User information (UID, username)
- Publication timestamp
- Full text content
- Engagement metrics (likes, reposts, comments)
- Direct post URLs

**User Data:**
- Basic info (username, verification status)
- Demographics (location, gender, birthday)
- Statistics (follower count, post count)
- Biography and IP location
- Account creation date

## 🚀 Quick Start

### Installation

#### Option 1: Poetry (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/weibo-crawler.git
cd weibo-crawler

# Install with poetry
poetry install

# Activate the environment
poetry shell
```

#### Option 2: Pip

```bash
pip install -e .
```

#### Option 3: Docker

```bash
docker build -t weibo-crawler .
```

### Configuration

1. Copy the example environment file:

```bash
cp .env.example .env
```

2. Edit `.env` and add your Weibo cookie:

```bash
WEIBO_COOKIE=your_cookie_here
```

**How to get your Weibo cookie:**

1. Go to [https://weibo.com/](https://weibo.com/)
2. Open Developer Tools (F12)
3. Go to the **Network** tab
4. Refresh the page (Ctrl+R) and select **XHR**
5. Click any request
6. Find the **Cookie** in request headers and copy the entire value
7. Paste it into your `.env` file

## 📖 Usage

### Command Line Interface

#### Crawl Posts

```bash
# Basic usage
weibo-crawler crawl-posts "中国" --format json

# Advanced search with date range
weibo-crawler crawl-posts "人工智能" \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --format json --format csv --format excel

# With filters
weibo-crawler crawl-posts "科技" \
  --filter hot \
  --sub-filter pictures \
  --max-pages 20 \
  --output my_search
```

**Available Filters:**
- **Primary**: `all`, `hot`, `original`, `verified`, `media`, `opinion`
- **Secondary**: `all`, `pictures`, `video`, `music`, `links`

#### Crawl Users

```bash
# Single or multiple users
weibo-crawler crawl-users 1234567890 9876543210 \
  --format json --format sqlite

# Custom output
weibo-crawler crawl-users 1234567890 \
  --output user_data \
  --format parquet
```

### Export Formats

| Format | Extension | Use Case |
|--------|-----------|----------|
| **JSON** | `.json` | API integration, web apps |
| **CSV** | `.csv` | Excel, data analysis |
| **Excel** | `.xlsx` | Business reports, sharing |
| **SQLite** | `.db` | Local database, queries |
| **Parquet** | `.parquet` | Big data, analytics (compressed, columnar) |

### Docker Usage

```bash
# Using docker-compose
docker-compose run weibo-crawler crawl-posts "中国" \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --format json

# Or build and run directly
docker build -t weibo-crawler .
docker run -v $(pwd)/output:/app/output \
  --env-file .env \
  weibo-crawler crawl-posts "中国" --format json
```

## 🏗️ Architecture

```
weibo-crawler/
├── src/weibo_crawler/
│   ├── models/              # Pydantic data models
│   │   ├── post.py         # Post, SearchParams, Filters
│   │   └── user.py         # User, UserBasicInfo, UserDetailInfo
│   ├── services/           # Business logic
│   │   ├── post_service.py # Post crawler with async
│   │   └── user_service.py # User crawler with async
│   ├── exporters/          # Multi-format exporters
│   │   ├── json.py
│   │   ├── csv.py
│   │   ├── excel.py
│   │   ├── sqlite.py
│   │   └── parquet.py
│   ├── utils/              # Utilities
│   │   ├── http.py         # Async HTTP client
│   │   ├── rate_limiter.py # Token bucket rate limiter
│   │   └── logger.py       # Loguru setup
│   ├── config.py           # Pydantic settings
│   └── cli.py              # Typer CLI with Rich UI
├── pyproject.toml          # Poetry dependencies
├── Dockerfile              # Docker image
├── docker-compose.yml      # Docker compose
└── .env.example            # Environment template
```

## 🎨 CLI Screenshots

**Crawling Posts:**
```
╭──────────── Search Configuration ────────────╮
│ Crawling Weibo Posts                        │
│                                              │
│ Query: 中国                                  │
│ Date Range: 2024-01-01 to 2024-01-31       │
│ Filter: hot / pictures                      │
│ Max Pages: 50                               │
╰──────────────────────────────────────────────╯

⠋ Crawling posts... ━━━━━━━━━━━━━━━━━━━━━━━━━ 100%

                    Sample Posts (first 10)
┏━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━┳━━━━━━━━━━┓
┃ ID        ┃ Username ┃ Text         ┃ Likes┃ Reposts ┃ Comments ┃
┡━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━╇━━━━━━━━━━┩
│ ...       │ ...      │ ...          │ ...  │ ...     │ ...      │
└───────────┴──────────┴──────────────┴──────┴─────────┴──────────┘

Exporting data...
  ✓ JSON: output/weibo_posts_20240115_143022.json
  ✓ CSV: output/weibo_posts_20240115_143022.csv

✓ Successfully crawled 245 posts!
```

## ⚙️ Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WEIBO_COOKIE` | *required* | Your Weibo authentication cookie |
| `RATE_LIMIT_PER_SECOND` | `0.2` | Requests per second (0.2 = 1 req/5s) |
| `MAX_CONCURRENT_REQUESTS` | `5` | Maximum concurrent requests |
| `MAX_RETRIES` | `3` | Maximum retry attempts |
| `OUTPUT_DIR` | `./output` | Output directory |
| `LOG_LEVEL` | `INFO` | Logging level |
| `USE_RANDOM_USER_AGENT` | `true` | Rotate user agents |

## 🔧 Development

### Setup Development Environment

```bash
# Install with dev dependencies
poetry install --with dev

# Run linters
poetry run black .
poetry run ruff check .
poetry run mypy src/

# Run tests
poetry run pytest
```

### Project Dependencies

**Core:**
- `httpx` - Async HTTP client
- `pydantic` v2 - Data validation
- `typer` + `rich` - Beautiful CLI
- `loguru` - Logging
- `beautifulsoup4` + `lxml` - HTML parsing
- `tenacity` - Retry logic

**Data Export:**
- `pandas` - DataFrame operations
- `openpyxl` - Excel support
- `aiosqlite` - Async SQLite
- `pyarrow` + `fastparquet` - Parquet support

## 📊 Performance

- **Async I/O**: Up to 10x faster than synchronous crawling
- **Rate Limiting**: Configurable to avoid IP bans
- **Memory Efficient**: Streaming exports for large datasets
- **Parquet Format**: 80%+ compression for big data

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Original inspiration: [dataabc/weibo-search](https://github.com/dataabc/weibo-search)
- Previous version: Legacy weibo-crawler codebase

## ⚠️ Disclaimer

This tool is for educational and research purposes only. Please respect Weibo's Terms of Service and robots.txt. Use responsibly and ethically.

## 🆚 Comparison with Legacy Version

| Feature | Legacy | Modern v2.0 |
|---------|--------|-------------|
| Python Version | 3.6 | 3.10+ |
| Architecture | Sync | Async/Await |
| HTTP Client | `requests` | `httpx` |
| Type Safety | None | Full Pydantic |
| CLI | Basic print | Rich + Typer |
| Export Formats | Excel only | 5 formats |
| Rate Limiting | Sleep only | Token bucket |
| Retry Logic | Basic | Exponential backoff |
| Configuration | Hardcoded | .env + Settings |
| Logging | Print statements | Loguru |
| Docker Support | None | Full |
| Code Quality | Untyped | Type hints + validation |

## 📮 Contact

For questions or issues, please open a GitHub issue.

---

**Made with ❤️ and modern Python**
