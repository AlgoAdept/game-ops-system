"""Repository layer for data access."""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
import sqlite3
from datetime import datetime
from src.models.entities import (
    Player, Match, PlayerMatchStats, SuspiciousFlag, 
    LeaderboardEntry, MatchInvitation, QueueEntry
)
from src.database.db_connection import get_db


class BaseRepository(ABC):
    """Base repository with common operations."""
    
    def __init__(self):
        self.db = get_db()
    
    @abstractmethod
    def create(self, entity) -> bool:
        pass
    
    @abstractmethod
    def read(self, entity_id: str):
        pass
    
    @abstractmethod
    def update(self, entity) -> bool:
        pass
    
    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        pass
    
    @abstractmethod
    def read_all(self) -> List:
        pass


class PlayerRepository(BaseRepository):
    """Repository for Player entities."""
    
    def create(self, player: Player) -> bool:
        """Create new player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO players 
                    (player_id, username, region, skill_rating, avg_ping, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    player.player_id,
                    player.username,
                    player.region,
                    player.skill_rating,
                    player.avg_ping,
                    player.created_at
                ))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def read(self, player_id: str) -> Optional[Player]:
        """Read player by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM players WHERE player_id = ?", (player_id,))
            row = cursor.fetchone()
            if row:
                return self._map_row_to_player(row)
            return None
    
    def read_by_username(self, username: str) -> Optional[Player]:
        """Read player by username."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM players WHERE username = ?", (username,))
            row = cursor.fetchone()
            if row:
                return self._map_row_to_player(row)
            return None
    
    def update(self, player: Player) -> bool:
        """Update player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE players SET
                region = ?, skill_rating = ?, suspicious_flag = ?,
                matches_played = ?, wins = ?, total_score = ?, avg_ping = ?
                WHERE player_id = ?
            """, (
                player.region,
                player.skill_rating,
                player.suspicious_flag,
                player.matches_played,
                player.wins,
                player.total_score,
                player.avg_ping,
                player.player_id
            ))
            return cursor.rowcount > 0
    
    def delete(self, player_id: str) -> bool:
        """Delete player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM players WHERE player_id = ?", (player_id,))
            return cursor.rowcount > 0
    
    def read_all(self) -> List[Player]:
        """Read all players."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM players ORDER BY created_at")
            rows = cursor.fetchall()
            return [self._map_row_to_player(row) for row in rows]
    
    def read_by_region(self, region: str) -> List[Player]:
        """Read players by region."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM players WHERE region = ? ORDER BY skill_rating DESC",
                (region,)
            )
            rows = cursor.fetchall()
            return [self._map_row_to_player(row) for row in rows]
    
    def read_non_suspicious(self) -> List[Player]:
        """Read all non-suspicious players."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM players WHERE suspicious_flag = 0")
            rows = cursor.fetchall()
            return [self._map_row_to_player(row) for row in rows]
    
    @staticmethod
    def _map_row_to_player(row: sqlite3.Row) -> Player:
        """Map database row to Player object."""
        return Player(
            player_id=row['player_id'],
            username=row['username'],
            region=row['region'],
            skill_rating=row['skill_rating'],
            suspicious_flag=bool(row['suspicious_flag']),
            matches_played=row['matches_played'],
            wins=row['wins'],
            total_score=row['total_score'],
            avg_ping=row['avg_ping'],
            created_at=datetime.fromisoformat(row['created_at'])
        )


class MatchRepository(BaseRepository):
    """Repository for Match entities."""
    
    def create(self, match: Match) -> bool:
        """Create new match."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO matches 
                (match_id, match_type, status, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                match.match_id,
                match.match_type,
                match.status,
                match.created_at
            ))
            return True
    
    def read(self, match_id: str) -> Optional[Match]:
        """Read match by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM matches WHERE match_id = ?", (match_id,))
            row = cursor.fetchone()
            if row:
                match = self._map_row_to_match(row)
                # Load participants
                cursor.execute(
                    "SELECT * FROM match_participants WHERE match_id = ?",
                    (match_id,)
                )
                for p_row in cursor.fetchall():
                    stats = self._map_row_to_match_stats(p_row)
                    match.participants.append(stats)
                return match
            return None
    
    def update(self, match: Match) -> bool:
        """Update match."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE matches SET
                status = ?, started_at = ?, ended_at = ?, duration_seconds = ?
                WHERE match_id = ?
            """, (
                match.status,
                match.started_at,
                match.ended_at,
                match.duration_seconds,
                match.match_id
            ))
            return cursor.rowcount > 0
    
    def delete(self, match_id: str) -> bool:
        """Delete match."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM matches WHERE match_id = ?", (match_id,))
            return cursor.rowcount > 0
    
    def read_all(self) -> List[Match]:
        """Read all matches."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM matches ORDER BY created_at DESC")
            rows = cursor.fetchall()
            matches = [self._map_row_to_match(row) for row in rows]
            
            # Load participants for each match
            for match in matches:
                cursor.execute(
                    "SELECT * FROM match_participants WHERE match_id = ?",
                    (match.match_id,)
                )
                for p_row in cursor.fetchall():
                    stats = self._map_row_to_match_stats(p_row)
                    match.participants.append(stats)
            
            return matches
    
    def read_by_player(self, player_id: str) -> List[Match]:
        """Read matches for a player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT m.* FROM matches m
                JOIN match_participants mp ON m.match_id = mp.match_id
                WHERE mp.player_id = ?
                ORDER BY m.created_at DESC
            """, (player_id,))
            rows = cursor.fetchall()
            matches = [self._map_row_to_match(row) for row in rows]
            
            for match in matches:
                cursor.execute(
                    "SELECT * FROM match_participants WHERE match_id = ?",
                    (match.match_id,)
                )
                for p_row in cursor.fetchall():
                    stats = self._map_row_to_match_stats(p_row)
                    match.participants.append(stats)
            
            return matches
    
    @staticmethod
    def _map_row_to_match(row: sqlite3.Row) -> Match:
        """Map database row to Match object."""
        return Match(
            match_id=row['match_id'],
            match_type=row['match_type'],
            status=row['status'],
            created_at=datetime.fromisoformat(row['created_at']),
            started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
            ended_at=datetime.fromisoformat(row['ended_at']) if row['ended_at'] else None,
            duration_seconds=row['duration_seconds']
        )
    
    @staticmethod
    def _map_row_to_match_stats(row: sqlite3.Row) -> PlayerMatchStats:
        """Map database row to PlayerMatchStats object."""
        return PlayerMatchStats(
            player_id=row['player_id'],
            match_id=row['match_id'],
            score=row['score'],
            kills=row['kills'],
            deaths=row['deaths'],
            ping_ms=row['ping_ms']
        )


class PlayerMatchStatsRepository(BaseRepository):
    """Repository for PlayerMatchStats."""
    
    def create(self, stats: PlayerMatchStats) -> bool:
        """Create match participant."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO match_participants
                    (participant_id, match_id, player_id, score, kills, deaths, ping_ms)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    f"{stats.match_id}_{stats.player_id}",
                    stats.match_id,
                    stats.player_id,
                    stats.score,
                    stats.kills,
                    stats.deaths,
                    stats.ping_ms
                ))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def read(self, entity_id: str):
        """Not used for match stats."""
        pass
    
    def update(self, stats: PlayerMatchStats) -> bool:
        """Update match stats."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE match_participants SET
                score = ?, kills = ?, deaths = ?, ping_ms = ?
                WHERE match_id = ? AND player_id = ?
            """, (
                stats.score,
                stats.kills,
                stats.deaths,
                stats.ping_ms,
                stats.match_id,
                stats.player_id
            ))
            return cursor.rowcount > 0
    
    def delete(self, entity_id: str) -> bool:
        """Not used for match stats."""
        return False
    
    def read_all(self) -> List[PlayerMatchStats]:
        """Not used."""
        return []


class SuspiciousFlagRepository(BaseRepository):
    """Repository for SuspiciousFlag entities."""
    
    def create(self, flag: SuspiciousFlag) -> bool:
        """Create suspicious flag."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO suspicious_flags
                (flag_id, player_id, reason, severity, detected_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                flag.flag_id,
                flag.player_id,
                flag.reason,
                flag.severity,
                flag.detected_at
            ))
            return True
    
    def read(self, flag_id: str) -> Optional[SuspiciousFlag]:
        """Read flag by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM suspicious_flags WHERE flag_id = ?", (flag_id,))
            row = cursor.fetchone()
            if row:
                return self._map_row_to_flag(row)
            return None
    
    def update(self, flag: SuspiciousFlag) -> bool:
        """Update flag."""
        return False  # Flags are typically immutable
    
    def delete(self, flag_id: str) -> bool:
        """Delete flag."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM suspicious_flags WHERE flag_id = ?", (flag_id,))
            return cursor.rowcount > 0
    
    def read_all(self) -> List[SuspiciousFlag]:
        """Read all suspicious flags."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM suspicious_flags ORDER BY detected_at DESC")
            rows = cursor.fetchall()
            return [self._map_row_to_flag(row) for row in rows]
    
    def read_by_player(self, player_id: str) -> List[SuspiciousFlag]:
        """Read flags for player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM suspicious_flags WHERE player_id = ? ORDER BY detected_at DESC",
                (player_id,)
            )
            rows = cursor.fetchall()
            return [self._map_row_to_flag(row) for row in rows]
    
    @staticmethod
    def _map_row_to_flag(row: sqlite3.Row) -> SuspiciousFlag:
        """Map database row to SuspiciousFlag."""
        return SuspiciousFlag(
            flag_id=row['flag_id'],
            player_id=row['player_id'],
            reason=row['reason'],
            severity=row['severity'],
            detected_at=datetime.fromisoformat(row['detected_at'])
        )


class LeaderboardRepository(BaseRepository):
    """Repository for Leaderboard entries."""
    
    def create(self, entry: LeaderboardEntry) -> bool:
        """Create/upsert leaderboard entry."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # Try update first
            cursor.execute("""
                UPDATE leaderboard SET
                leaderboard_score = ?, total_score = ?, kills = ?, deaths = ?,
                matches_played = ?, wins = ?, kd_ratio = ?,
                suspicious_flag = ?, last_updated = CURRENT_TIMESTAMP
                WHERE player_id = ?
            """, (
                entry.leaderboard_score,
                entry.total_score,
                entry.kills,
                entry.deaths,
                entry.matches_played,
                entry.wins,
                entry.kd_ratio,
                entry.suspicious_flag,
                entry.player_id
            ))
            
            # If no rows affected, insert
            if cursor.rowcount == 0:
                cursor.execute("""
                    INSERT INTO leaderboard
                    (player_id, username, region, leaderboard_score, total_score,
                     kills, deaths, matches_played, wins, kd_ratio, suspicious_flag)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.player_id,
                    entry.username,
                    entry.region,
                    entry.leaderboard_score,
                    entry.total_score,
                    entry.kills,
                    entry.deaths,
                    entry.matches_played,
                    entry.wins,
                    entry.kd_ratio,
                    entry.suspicious_flag
                ))
            return True
    
    def read(self, player_id: str) -> Optional[LeaderboardEntry]:
        """Read leaderboard entry."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM leaderboard WHERE player_id = ?", (player_id,))
            row = cursor.fetchone()
            if row:
                return self._map_row_to_entry(row)
            return None
    
    def update(self, entry: LeaderboardEntry) -> bool:
        """Update leaderboard entry."""
        return self.create(entry)
    
    def delete(self, player_id: str) -> bool:
        """Delete leaderboard entry."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM leaderboard WHERE player_id = ?", (player_id,))
            return cursor.rowcount > 0
    
    def read_all(self) -> List[LeaderboardEntry]:
        """Read all leaderboard entries ordered by score."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM leaderboard
                WHERE suspicious_flag = 0
                ORDER BY leaderboard_score DESC
            """)
            rows = cursor.fetchall()
            return [self._map_row_to_entry(row) for row in rows]
    
    def read_by_region(self, region: str) -> List[LeaderboardEntry]:
        """Read leaderboard for region."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM leaderboard
                WHERE region = ? AND suspicious_flag = 0
                ORDER BY leaderboard_score DESC
            """, (region,))
            rows = cursor.fetchall()
            return [self._map_row_to_entry(row) for row in rows]
    
    def read_suspicious(self) -> List[LeaderboardEntry]:
        """Read suspicious players from leaderboard."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM leaderboard
                WHERE suspicious_flag = 1
                ORDER BY leaderboard_score DESC
            """)
            rows = cursor.fetchall()
            return [self._map_row_to_entry(row) for row in rows]
    
    @staticmethod
    def _map_row_to_entry(row: sqlite3.Row) -> LeaderboardEntry:
        """Map database row to LeaderboardEntry."""
        return LeaderboardEntry(
            player_id=row['player_id'],
            username=row['username'],
            region=row['region'],
            leaderboard_score=row['leaderboard_score'],
            total_score=row['total_score'],
            kills=row['kills'],
            deaths=row['deaths'],
            matches_played=row['matches_played'],
            wins=row['wins'],
            kd_ratio=row['kd_ratio'],
            suspicious_flag=bool(row['suspicious_flag'])
        )


class MatchInvitationRepository(BaseRepository):
    """Repository for MatchInvitation."""
    
    def create(self, invitation: MatchInvitation) -> bool:
        """Create invitation."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO match_invitations
                (invitation_id, from_player_id, to_player_id, status, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                invitation.invitation_id,
                invitation.from_player_id,
                invitation.to_player_id,
                invitation.status,
                invitation.created_at
            ))
            return True
    
    def read(self, invitation_id: str) -> Optional[MatchInvitation]:
        """Read invitation."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM match_invitations WHERE invitation_id = ?",
                (invitation_id,)
            )
            row = cursor.fetchone()
            if row:
                return self._map_row_to_invitation(row)
            return None
    
    def update(self, invitation: MatchInvitation) -> bool:
        """Update invitation."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE match_invitations SET
                status = ?, responded_at = ?
                WHERE invitation_id = ?
            """, (
                invitation.status,
                invitation.responded_at,
                invitation.invitation_id
            ))
            return cursor.rowcount > 0
    
    def delete(self, invitation_id: str) -> bool:
        """Delete invitation."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM match_invitations WHERE invitation_id = ?",
                (invitation_id,)
            )
            return cursor.rowcount > 0
    
    def read_all(self) -> List[MatchInvitation]:
        """Read all invitations."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM match_invitations ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [self._map_row_to_invitation(row) for row in rows]
    
    def read_pending_for_player(self, to_player_id: str) -> List[MatchInvitation]:
        """Read pending invitations for player."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM match_invitations
                WHERE to_player_id = ? AND status = 'PENDING'
                ORDER BY created_at DESC
            """, (to_player_id,))
            rows = cursor.fetchall()
            return [self._map_row_to_invitation(row) for row in rows]
    
    @staticmethod
    def _map_row_to_invitation(row: sqlite3.Row) -> MatchInvitation:
        """Map database row to MatchInvitation."""
        return MatchInvitation(
            invitation_id=row['invitation_id'],
            from_player_id=row['from_player_id'],
            to_player_id=row['to_player_id'],
            status=row['status'],
            created_at=datetime.fromisoformat(row['created_at']),
            responded_at=datetime.fromisoformat(row['responded_at']) if row['responded_at'] else None
        )
