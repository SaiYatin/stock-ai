"""
Stock-AI first-time setup script.

Performs initial project setup:
1. Checks Docker is available
2. Starts infrastructure (PostgreSQL, Redis)
3. Waits for services to be ready
4. Runs database migrations
5. Seeds sample Indian stocks
6. Triggers initial market data fetch
"""

import asyncio
import subprocess
import sys
import time
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).parent.parent

# Sample Indian stocks to seed
SEED_STOCKS = [
    ("RELIANCE.NS", "NSE"),
    ("TCS.NS", "NSE"),
    ("INFY.NS", "NSE"),
    ("HDFCBANK.NS", "NSE"),
    ("ITC.NS", "NSE"),
    ("SBIN.NS", "NSE"),
    ("WIPRO.NS", "NSE"),
    ("BHARTIARTL.NS", "NSE"),
    ("ICICIBANK.NS", "NSE"),
    ("LT.NS", "NSE"),
]


def run_cmd(cmd: list[str], cwd: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a shell command and return the result."""
    print(f"  → Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd or str(PROJECT_ROOT), capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"  ✗ Command failed: {result.stderr}")
        sys.exit(1)
    return result


def check_docker():
    """Verify Docker is installed and running."""
    print("\n🐳 Checking Docker...")
    result = run_cmd(["docker", "info"], check=False)
    if result.returncode != 0:
        print("  ✗ Docker is not running. Please start Docker Desktop and try again.")
        sys.exit(1)
    print("  ✓ Docker is running")


def start_infrastructure():
    """Start PostgreSQL and Redis via docker-compose."""
    print("\n🚀 Starting infrastructure (PostgreSQL + Redis)...")
    compose_file = PROJECT_ROOT / "docker" / "docker-compose.yml"
    run_cmd(["docker", "compose", "-f", str(compose_file), "up", "-d"])
    print("  ✓ Infrastructure started")


def wait_for_postgres(max_retries: int = 30):
    """Wait until PostgreSQL is accepting connections."""
    print("\n⏳ Waiting for PostgreSQL to be ready...")
    for i in range(max_retries):
        result = run_cmd(
            ["docker", "exec", "stockai-postgres", "pg_isready", "-U", "stockai", "-d", "stockai"],
            check=False,
        )
        if result.returncode == 0:
            print("  ✓ PostgreSQL is ready")
            return
        time.sleep(1)
        print(f"  ... attempt {i + 1}/{max_retries}")
    print("  ✗ PostgreSQL failed to start in time")
    sys.exit(1)


def wait_for_redis(max_retries: int = 15):
    """Wait until Redis is accepting connections."""
    print("\n⏳ Waiting for Redis to be ready...")
    for i in range(max_retries):
        result = run_cmd(
            ["docker", "exec", "stockai-redis", "redis-cli", "ping"],
            check=False,
        )
        if result.returncode == 0 and "PONG" in result.stdout:
            print("  ✓ Redis is ready")
            return
        time.sleep(1)
        print(f"  ... attempt {i + 1}/{max_retries}")
    print("  ✗ Redis failed to start in time")
    sys.exit(1)


def run_migrations():
    """Run Alembic database migrations."""
    print("\n📦 Running database migrations...")
    run_cmd([sys.executable, "-m", "alembic", "upgrade", "head"])
    print("  ✓ Migrations complete")


async def seed_stocks():
    """Seed the database with sample Indian stocks."""
    print("\n🌱 Seeding sample Indian stocks...")

    # Import here to avoid import errors before dependencies are installed
    from backend.database import async_session_maker
    from backend.services.stock_service import create_stock

    async with async_session_maker() as db:
        for ticker, exchange in SEED_STOCKS:
            try:
                stock = await create_stock(db, ticker=ticker, exchange=exchange)
                print(f"  ✓ Added: {stock.ticker} ({stock.name})")
            except Exception as e:
                print(f"  ⚠ Skipped {ticker}: {e}")
        await db.commit()

    print(f"  ✓ Seeded {len(SEED_STOCKS)} stocks")


async def fetch_initial_data():
    """Trigger initial market data fetch for all seeded stocks."""
    print("\n📊 Fetching initial market data (this may take a minute)...")

    from backend.database import async_session_maker
    from backend.services.market_data_service import bulk_fetch_prices

    async with async_session_maker() as db:
        result = await bulk_fetch_prices(db)
        await db.commit()

    print(f"  ✓ Fetched price data for {result.get('stocks_processed', 0)} stocks")


def copy_env_file():
    """Copy .env.example to .env if it doesn't exist."""
    env_file = PROJECT_ROOT / ".env"
    example_file = PROJECT_ROOT / ".env.example"
    if not env_file.exists() and example_file.exists():
        print("\n📄 Creating .env from .env.example...")
        import shutil
        shutil.copy(example_file, env_file)
        print("  ✓ Created .env file")
    else:
        print("\n📄 .env file already exists")


def print_summary():
    """Print setup completion summary."""
    print("\n" + "=" * 60)
    print("  ✅ Stock-AI setup complete!")
    print("=" * 60)
    print()
    print("  To start the development servers:")
    print("    .\\scripts\\dev.ps1")
    print()
    print("  Or manually:")
    print("    uvicorn backend.main:app --reload --port 8000")
    print("    cd frontends && npm run dev")
    print()
    print("  API docs: http://localhost:8000/docs")
    print("  Frontend: http://localhost:5173")
    print("=" * 60)


def main():
    """Run the full setup sequence."""
    print("=" * 60)
    print("  🚀 Stock-AI V1 Setup")
    print("=" * 60)

    copy_env_file()
    check_docker()
    start_infrastructure()
    wait_for_postgres()
    wait_for_redis()
    run_migrations()

    # Seed data (async operations)
    try:
        asyncio.run(seed_stocks())
        asyncio.run(fetch_initial_data())
    except Exception as e:
        print(f"\n  ⚠ Data seeding encountered errors: {e}")
        print("  You can re-run seeding later or add stocks manually via the UI.")

    print_summary()


if __name__ == "__main__":
    main()
