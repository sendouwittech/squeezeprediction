"""SQLite storage for scan results and watchlists"""
import sqlite3
import aiosqlite
from typing import List, Dict, Optional
from datetime import datetime
import json

from app.config import settings


async def init_database():
    """Initialize database tables"""
    async with aiosqlite.connect(settings.db_path) as db:
        # Scan results table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS scan_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                scan_date TIMESTAMP NOT NULL,
                price REAL,
                short_percent_float REAL,
                days_to_cover REAL,
                squeeze_score REAL,
                features TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Watchlists table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS watchlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                tickers TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Historical squeeze events table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS squeeze_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                event_date DATE NOT NULL,
                peak_price REAL,
                start_price REAL,
                gain_percent REAL,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, event_date)
            )
        """)

        await db.commit()

    print(f"✓ Database initialized at {settings.db_path}")


async def save_scan_result(
    ticker: str,
    price: float,
    short_percent_float: float,
    days_to_cover: float,
    squeeze_score: float,
    features: Dict = None
):
    """Save a single scan result"""
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            INSERT INTO scan_results
            (ticker, scan_date, price, short_percent_float, days_to_cover, squeeze_score, features)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            ticker,
            datetime.now(),
            price,
            short_percent_float,
            days_to_cover,
            squeeze_score,
            json.dumps(features) if features else None
        ))
        await db.commit()


async def save_scan_batch(results: List[Dict]):
    """Save multiple scan results"""
    async with aiosqlite.connect(settings.db_path) as db:
        for result in results:
            await db.execute("""
                INSERT INTO scan_results
                (ticker, scan_date, price, short_percent_float, days_to_cover, squeeze_score, features)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                result['ticker'],
                datetime.now(),
                result.get('price'),
                result.get('short_int_pct'),
                result.get('days_to_cover'),
                result.get('squeeze_score'),
                json.dumps(result.get('features')) if result.get('features') else None
            ))
        await db.commit()


async def get_recent_scans(ticker: str = None, limit: int = 100) -> List[Dict]:
    """Get recent scan results"""
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row

        if ticker:
            cursor = await db.execute("""
                SELECT * FROM scan_results
                WHERE ticker = ?
                ORDER BY scan_date DESC
                LIMIT ?
            """, (ticker, limit))
        else:
            cursor = await db.execute("""
                SELECT * FROM scan_results
                ORDER BY scan_date DESC
                LIMIT ?
            """, (limit,))

        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def create_watchlist(name: str, tickers: List[str]):
    """Create or update a watchlist"""
    async with aiosqlite.connect(settings.db_path) as db:
        tickers_str = ','.join(tickers)

        await db.execute("""
            INSERT INTO watchlists (name, tickers)
            VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET
                tickers = excluded.tickers,
                updated_at = CURRENT_TIMESTAMP
        """, (name, tickers_str))

        await db.commit()


async def get_watchlist(name: str) -> Optional[List[str]]:
    """Get tickers from a watchlist"""
    async with aiosqlite.connect(settings.db_path) as db:
        cursor = await db.execute("""
            SELECT tickers FROM watchlists WHERE name = ?
        """, (name,))

        row = await cursor.fetchone()

        if row:
            return row[0].split(',')
        return None


async def list_watchlists() -> List[Dict]:
    """List all watchlists"""
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute("""
            SELECT name, tickers, created_at, updated_at
            FROM watchlists
            ORDER BY updated_at DESC
        """)

        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def add_squeeze_event(
    ticker: str,
    event_date: str,
    peak_price: float,
    start_price: float,
    notes: str = None
):
    """Record a historical squeeze event"""
    gain_percent = ((peak_price / start_price) - 1) * 100 if start_price > 0 else 0

    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            INSERT OR REPLACE INTO squeeze_events
            (ticker, event_date, peak_price, start_price, gain_percent, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (ticker, event_date, peak_price, start_price, gain_percent, notes))

        await db.commit()


async def get_squeeze_events(ticker: str = None) -> List[Dict]:
    """Get historical squeeze events"""
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row

        if ticker:
            cursor = await db.execute("""
                SELECT * FROM squeeze_events
                WHERE ticker = ?
                ORDER BY event_date DESC
            """, (ticker,))
        else:
            cursor = await db.execute("""
                SELECT * FROM squeeze_events
                ORDER BY event_date DESC
            """)

        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
