"""Domain models for Game Operations System."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
import uuid


@dataclass
class Player:
    """Player model representing a game player."""
    player_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    username: str = ""
    region: str = ""
    skill_rating: float = 1000.0
    suspicious_flag: bool = False
    matches_played: int = 0
    wins: int = 0
    total_score: int = 0
    avg_ping: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    
    def __repr__(self) -> str:
        status = "🚩 SUSPICIOUS" if self.suspicious_flag else "✓ Normal"
        return (f"Player({self.username}, Skill={self.skill_rating:.0f}, "
                f"Region={self.region}, Status={status})")


@dataclass
class PlayerMatchStats:
    """Statistics for a player in a specific match."""
    player_id: str
    match_id: str
    score: int
    kills: int
    deaths: int
    ping_ms: int
    
    @property
    def kd_ratio(self) -> float:
        """Calculate kill-death ratio."""
        if self.deaths == 0:
            return float(self.kills)
        return self.kills / self.deaths


@dataclass
class Match:
    """Match model representing a single game session."""
    match_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    match_type: str = ""  # "INVITE" or "RANDOM"
    status: str = "CREATED"  # CREATED, STARTED, ENDED
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_seconds: int = 0
    participants: List[PlayerMatchStats] = field(default_factory=list)
    
    def add_participant(self, player_id: str, score: int, kills: int, 
                       deaths: int, ping_ms: int):
        """Add participant to match."""
        stats = PlayerMatchStats(
            player_id=player_id,
            match_id=self.match_id,
            score=score,
            kills=kills,
            deaths=deaths,
            ping_ms=ping_ms
        )
        self.participants.append(stats)
    
    def get_participant(self, player_id: str) -> Optional[PlayerMatchStats]:
        """Get participant stats by player ID."""
        for p in self.participants:
            if p.player_id == player_id:
                return p
        return None


@dataclass
class SuspiciousFlag:
    """Record of suspicious player detection."""
    flag_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    player_id: str = ""
    reason: str = ""
    severity: str = "MEDIUM"  # LOW, MEDIUM, HIGH, CRITICAL
    detected_at: datetime = field(default_factory=datetime.now)
    
    def __repr__(self) -> str:
        return f"SuspiciousFlag({self.player_id}, {self.reason}, {self.severity})"


@dataclass
class LeaderboardEntry:
    """Leaderboard entry for a player."""
    player_id: str
    username: str
    region: str
    leaderboard_score: float
    total_score: int
    kills: int
    deaths: int
    matches_played: int
    wins: int
    kd_ratio: float
    suspicious_flag: bool
    rank: int = 0  # Will be set after sorting


@dataclass
class MatchInvitation:
    """Invitation for invite-based matchmaking."""
    invitation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    from_player_id: str = ""
    to_player_id: str = ""
    status: str = "PENDING"  # PENDING, ACCEPTED, REJECTED
    created_at: datetime = field(default_factory=datetime.now)
    responded_at: Optional[datetime] = None


@dataclass
class QueueEntry:
    """Entry in matchmaking queue."""
    queue_entry_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    player_id: str = ""
    queue_type: str = "RANDOM"
    joined_at: datetime = field(default_factory=datetime.now)
