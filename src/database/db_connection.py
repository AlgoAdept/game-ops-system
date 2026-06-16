"""Database connection and initialization module."""
import sqlite3
import os
from contextlib import contextmanager
from typing import Generator

DB_PATH = "game_ops.db"


class DatabaseConnection:
    """Singleton database connection manager."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()
    
    def _init_db(self):
        """Initialize database if it doesn't exist."""
        if not os.path.exists(self.db_path):
            self._create_schema()
    
    @contextmanager
    def get_connection(self) -> Generator:
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _create_schema(self):
        """Create database schema."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Players table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    player_id TEXT PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    region TEXT NOT NULL,
                    skill_rating REAL NOT NULL DEFAULT 1000.0,
                    suspicious_flag BOOLEAN DEFAULT 0,
                    matches_played INTEGER DEFAULT 0,
                    wins INTEGER DEFAULT 0,
                    total_score INTEGER DEFAULT 0,
                    avg_ping REAL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Matches table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS matches (
                    match_id TEXT PRIMARY KEY,
                    match_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    started_at TIMESTAMP,
                    ended_at TIMESTAMP,
                    duration_seconds INTEGER
                )
            """)
            
            # Match participants
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS match_participants (
                    participant_id TEXT PRIMARY KEY,
                    match_id TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    kills INTEGER NOT NULL,
                    deaths INTEGER NOT NULL,
                    ping_ms INTEGER NOT NULL,
                    FOREIGN KEY (match_id) REFERENCES matches(match_id),
                    FOREIGN KEY (player_id) REFERENCES players(player_id),
                    UNIQUE(match_id, player_id)
                )
            """)
            
            # Leaderboard (denormalized for fast queries)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS leaderboard (
                    player_id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    region TEXT NOT NULL,
                    leaderboard_score REAL NOT NULL,
                    total_score INTEGER NOT NULL,
                    kills INTEGER NOT NULL,
                    deaths INTEGER NOT NULL,
                    matches_played INTEGER NOT NULL,
                    wins INTEGER NOT NULL,
                    kd_ratio REAL NOT NULL,
                    suspicious_flag BOOLEAN DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(player_id)
                )
            """)
            
            # Suspicious flags tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS suspicious_flags (
                    flag_id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(player_id)
                )
            """)
            
            # Matchmaking queue
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS matchmaking_queue (
                    queue_entry_id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    queue_type TEXT NOT NULL,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(player_id)
                )
            """)
            
            # Match invitations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS match_invitations (
                    invitation_id TEXT PRIMARY KEY,
                    from_player_id TEXT NOT NULL,
                    to_player_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    responded_at TIMESTAMP,
                    FOREIGN KEY (from_player_id) REFERENCES players(player_id),
                    FOREIGN KEY (to_player_id) REFERENCES players(player_id)
                )
            """)
            
            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_players_region ON players(region)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_match_participants_player ON match_participants(player_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leaderboard_score ON leaderboard(leaderboard_score DESC)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leaderboard_region ON leaderboard(region)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_suspicious_player ON suspicious_flags(player_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_queue_player ON matchmaking_queue(player_id)")
            
            conn.commit()


def get_db() -> DatabaseConnection:
    """Get or create database connection instance."""
    return DatabaseConnection()
