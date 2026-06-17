"""Business logic layer - Services."""
from typing import List, Optional, Tuple
from datetime import datetime
import uuid
import random

from src.models.entities import (
    Player, Match, PlayerMatchStats, SuspiciousFlag,
    LeaderboardEntry, MatchInvitation, QueueEntry
)
from src.repositories.repositories import (
    PlayerRepository, MatchRepository, PlayerMatchStatsRepository,
    SuspiciousFlagRepository, LeaderboardRepository, MatchInvitationRepository
)
from src.events.event_bus import get_event_bus, MatchEndedEvent, SuspiciousPlayerDetectedEvent, EventObserver
from src.strategies.matchmaking_strategies import (
    MatchmakingStrategy, InviteMatchStrategy, RandomMatchStrategy
)
from src.strategies.match_factory import MatchFactoryProvider


class PlayerService:
    """Service for player management."""
    
    def __init__(self, player_repo: PlayerRepository):
        self.player_repo = player_repo
    
    def register_player(self, username: str, region: str) -> Tuple[bool, str, Optional[Player]]:
        """Register new player."""
        # Validate input
        if not username or not region:
            return False, "Username and region are required", None
        
        # Check if username exists
        existing = self.player_repo.read_by_username(username)
        if existing:
            return False, f"Username '{username}' already exists", None
        
        # Create player
        player = Player(
            username=username,
            region=region,
            skill_rating=1000.0,
            avg_ping=random.randint(20, 100)
        )
        
        success = self.player_repo.create(player)
        if success:
            return True, f"Player '{username}' registered successfully", player
        else:
            return False, "Failed to register player", None
    
    def get_player(self, player_id: str) -> Optional[Player]:
        """Get player by ID."""
        return self.player_repo.read(player_id)
    
    def get_player_by_username(self, username: str) -> Optional[Player]:
        """Get player by username."""
        return self.player_repo.read_by_username(username)
    
    def get_all_players(self) -> List[Player]:
        """Get all players."""
        return self.player_repo.read_all()
    
    def get_players_by_region(self, region: str) -> List[Player]:
        """Get players by region."""
        return self.player_repo.read_by_region(region)
    
    def update_player_stats(self, player: Player) -> bool:
        """Update player statistics."""
        return self.player_repo.update(player)


class MatchService:
    """Service for match management."""
    
    def __init__(
        self,
        match_repo: MatchRepository,
        player_repo: PlayerRepository,
        stats_repo: PlayerMatchStatsRepository,
        player_service: PlayerService
    ):
        self.match_repo = match_repo
        self.player_repo = player_repo
        self.stats_repo = stats_repo
        self.player_service = player_service
        self.event_bus = get_event_bus()
    
    def create_match(self, match_type: str, players: List[Player]) -> Optional[Match]:
        """Create new match."""
        if not players or len(players) < 2:
            return None
        
        factory = MatchFactoryProvider.get_factory(match_type)
        match = factory.create_match(players)
        
        success = self.match_repo.create(match)
        return match if success else None
    
    def start_match(self, match: Match) -> bool:
        """Start a match."""
        match.status = "STARTED"
        match.started_at = datetime.now()
        return self.match_repo.update(match)
    
    def submit_match_result(
        self,
        match: Match,
        player_stats: List[PlayerMatchStats]
    ) -> bool:
        """
        Submit match results and end match.
        Triggers MatchEndedEvent.
        """
        # Save participant stats
        for stats in player_stats:
            self.stats_repo.create(stats)
        
        # Update match
        match.status = "ENDED"
        match.ended_at = datetime.now()
        
        if match.started_at:
            duration = (match.ended_at - match.started_at).total_seconds()
            match.duration_seconds = int(duration)
        
        match.participants = player_stats
        
        self.match_repo.update(match)
        
        # Update player stats
        self._update_player_stats_from_match(match)
        
        # Publish match ended event
        event = MatchEndedEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            match=match
        )
        self.event_bus.publish(event)
        
        return True
    
    def _update_player_stats_from_match(self, match: Match):
        """Update player statistics after match."""
        for stats in match.participants:
            player = self.player_service.get_player(stats.player_id)
            if player:
                player.matches_played += 1
                player.total_score += stats.score
                player.avg_ping = (player.avg_ping + stats.ping_ms) / 2
                
                # Simple win logic: highest score wins
                if stats.score == max(s.score for s in match.participants):
                    player.wins += 1
                
                # Update skill rating based on performance
                self._update_skill_rating(player, stats)
                
                self.player_repo.update(player)
    
    def _update_skill_rating(self, player: Player, stats: PlayerMatchStats):
        """Update skill rating based on match performance."""
        # Simplified skill update: +20 for good performance, -10 for bad
        if stats.score > 1000:
            player.skill_rating += 20
        elif stats.score < 500:
            player.skill_rating -= 10
        
        # Ensure skill rating doesn't go too low
        player.skill_rating = max(500, player.skill_rating)
    
    def get_match(self, match_id: str) -> Optional[Match]:
        """Get match by ID."""
        return self.match_repo.read(match_id)
    
    def get_player_matches(self, player_id: str) -> List[Match]:
        """Get all matches for a player."""
        return self.match_repo.read_by_player(player_id)


class LeaderboardService:
    """Service for leaderboard management."""
    
    def __init__(
        self,
        leaderboard_repo: LeaderboardRepository,
        player_repo: PlayerRepository,
        match_repo: MatchRepository
    ):
        self.leaderboard_repo = leaderboard_repo
        self.player_repo = player_repo
        self.match_repo = match_repo
        self.event_bus = get_event_bus()
        
        # Subscribe to match ended event
        self.event_bus.subscribe("MATCH_ENDED", self)
    
    def update(self, event):
        """Observer pattern update method - triggered on match end."""
        if event.get_event_type() == "MATCH_ENDED":
            self._update_leaderboard_from_match(event.match)
    
    def _update_leaderboard_from_match(self, match: Match):
        """Update leaderboard after match ends."""
        for stats in match.participants:
            player = self.player_repo.read(stats.player_id)
            if player and not player.suspicious_flag:
                entry = self._calculate_leaderboard_entry(player, stats)
                self.leaderboard_repo.create(entry)
    
    def _calculate_leaderboard_entry(self, player: Player, stats: PlayerMatchStats) -> LeaderboardEntry:
        """Calculate leaderboard score for player."""
        # Leaderboard score formula:
        # 40% total score + 30% K/D ratio + 20% win rate + 10% consistency
        
        kd_ratio = stats.kd_ratio if stats.deaths > 0 else float(stats.kills)
        
        # Normalize components to 0-100 scale
        score_component = min(100, (player.total_score / 10000) * 100)
        kd_component = min(100, (kd_ratio / 5) * 100)
        
        win_rate = (player.wins / max(1, player.matches_played)) * 100
        win_component = min(100, win_rate)
        
        # Consistency: lower ping and higher matches played
        consistency_score = min(100, (player.matches_played / 50) * 100) * 0.5
        consistency_score += min(100, (1 - player.avg_ping / 200) * 100) * 0.5
        
        leaderboard_score = (
            score_component * 0.40 +
            kd_component * 0.30 +
            win_component * 0.20 +
            consistency_score * 0.10
        )
        
        return LeaderboardEntry(
            player_id=player.player_id,
            username=player.username,
            region=player.region,
            leaderboard_score=leaderboard_score,
            total_score=player.total_score,
            kills=stats.kills,
            deaths=stats.deaths,
            matches_played=player.matches_played,
            wins=player.wins,
            kd_ratio=kd_ratio,
            suspicious_flag=player.suspicious_flag
        )
    
    def get_global_leaderboard(self) -> List[LeaderboardEntry]:
        """Get global leaderboard."""
        entries = self.leaderboard_repo.read_all()
        return self._add_ranks(entries)
    
    def get_region_leaderboard(self, region: str) -> List[LeaderboardEntry]:
        """Get leaderboard for specific region."""
        entries = self.leaderboard_repo.read_by_region(region)
        return self._add_ranks(entries)
    
    @staticmethod
    def _add_ranks(entries: List[LeaderboardEntry]) -> List[LeaderboardEntry]:
        """Add rank to each entry."""
        for i, entry in enumerate(entries, 1):
            entry.rank = i
        return entries
    
    def get_player_rank(self, player_id: str) -> Optional[Tuple[int, LeaderboardEntry]]:
        """Get rank of specific player."""
        leaderboard = self.get_global_leaderboard()
        for i, entry in enumerate(leaderboard, 1):
            if entry.player_id == player_id:
                return i, entry
        return None


class SuspiciousDetectionService:
    """Service for detecting suspicious players using hybrid approach."""
    
    # Detection thresholds
    INSTANT_DETECTION_THRESHOLDS = {
        "max_score": 50000,
        "min_match_duration_sec": 30,
        "max_kd_ratio": 20.0,
    }
    
    PATTERN_DETECTION_THRESHOLDS = {
        "abnormal_score_frequency": 0.8,  # 80% of matches have abnormal scores
        "min_matches_for_pattern": 5
    }
    
    def __init__(
        self,
        suspicious_repo: SuspiciousFlagRepository,
        player_repo: PlayerRepository,
        match_repo: MatchRepository
    ):
        self.suspicious_repo = suspicious_repo
        self.player_repo = player_repo
        self.match_repo = match_repo
        self.event_bus = get_event_bus()
        
        # Subscribe to match ended event
        self.event_bus.subscribe("MATCH_ENDED", self)
    
    def update(self, event):
        """Triggered automatically after match."""

        if event.get_event_type() != "MATCH_ENDED":
            return

        print(
            "\n[Running Instant "
            "Suspicious Detection]"
        )

        self.detect_suspicious_players_instant(
            event.match
        )

        for stats in event.match.participants:

            player = self.player_repo.read(
                stats.player_id
            )

            if (
                player
                and player.matches_played > 0
                and player.matches_played % 5 == 0
            ):

                print(
                    f"\n[Running Historical "
                    f"Analysis for "
                    f"{player.username}]"
                )

                self.detect_suspicious_patterns_historical(
                    player
                )
    
    def detect_suspicious_players_instant(self, match: Match):
        """
        Layer 1: Instant detection on match submission.
        Runs immediately when match results are submitted.
        """
        for stats in match.participants:
            player = self.player_repo.read(stats.player_id)
            if not player:
                continue
            
            reason = self._check_instant_violations(stats, match)
            if reason:
                self._flag_suspicious_player(player, reason, "HIGH")
    
    def _check_instant_violations(self, stats: PlayerMatchStats, match: Match) -> Optional[str]:
        """Check for instant suspicious indicators."""
        thresholds = self.INSTANT_DETECTION_THRESHOLDS
        
        # Check 1: Impossible score
        if stats.score > thresholds["max_score"]:
            return f"Impossible score: {stats.score}"
        
        # Check 2: Huge score in suspiciously short match
        if (match.duration_seconds and 
            match.duration_seconds < thresholds["min_match_duration_sec"] and
            stats.score > 5000):
            return f"Extreme score {stats.score} in {match.duration_seconds}s"
        
        # Check 3: Unrealistic K/D ratio
        if stats.kd_ratio > thresholds["max_kd_ratio"]:
            return f"Unrealistic K/D ratio: {stats.kd_ratio:.1f}"
        
        return None
    
    def detect_suspicious_patterns_historical(self, player: Player):
        """
        Pattern detection
        after every 5 matches.
        """

        matches = self.match_repo.read_by_player(
            player.player_id
        )

        if len(matches) < 5:
            return

        recent_matches = matches[-5:]

        high_kd_count = 0
        abnormal_score_count = 0
        score_history = []

        for match in recent_matches:

            stats = match.get_participant(
                player.player_id
            )

            if not stats:
                continue

            score_history.append(
                stats.score
            )

            if stats.kd_ratio > 10:
                high_kd_count += 1

            if stats.score > 10000:
                abnormal_score_count += 1

        avg_score = (
            sum(score_history)
            / len(score_history)
        )

        latest_score = score_history[-1]

        sudden_spike = (
            latest_score > avg_score * 3
        )

        reasons = []

        if high_kd_count >= 4:
            reasons.append(
                "Repeated High KD Ratio"
            )

        if abnormal_score_count >= 3:
            reasons.append(
                "Repeated Abnormal Scores"
            )

        if sudden_spike:
            reasons.append(
                "Sudden Performance Spike"
            )

        if reasons:

            print(
                "\n⚠ Suspicious "
                "Pattern Detected"
            )

            self._flag_suspicious_player(
                player,
                ", ".join(reasons),
                "MEDIUM"
            )
    
    def _is_abnormal_score(self, stats: PlayerMatchStats, match: Match) -> bool:
        """Check if score is abnormal for match duration."""
        if not match.duration_seconds:
            return False
        
        # More than 1000 points per minute is abnormal
        score_per_minute = stats.score / (match.duration_seconds / 60)
        return score_per_minute > 1000
    
    def _flag_suspicious_player(self, player: Player, reason: str, severity: str):
        """Flag a player as suspicious."""
        # Check if already flagged
        existing_flags = self.suspicious_repo.read_by_player(player.player_id)
        if existing_flags:
            return  # Already flagged
        
        # Create flag
        flag = SuspiciousFlag(
            player_id=player.player_id,
            reason=reason,
            severity=severity
        )
        
        self.suspicious_repo.create(flag)
        
        # Update player
        player.suspicious_flag = True
        self.player_repo.update(player)
        
        # Publish event
        event = SuspiciousPlayerDetectedEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            player_id=player.player_id,
            reason=reason,
            severity=severity
        )
        self.event_bus.publish(event)
    
    def get_suspicious_players(self) -> List[Tuple[Player, List[SuspiciousFlag]]]:
        """Get all suspicious players."""
        all_flags = self.suspicious_repo.read_all()
        result = []
        
        seen_players = set()
        for flag in all_flags:
            if flag.player_id not in seen_players:
                player = self.player_repo.read(flag.player_id)
                if player:
                    flags = self.suspicious_repo.read_by_player(flag.player_id)
                    result.append((player, flags))
                    seen_players.add(flag.player_id)
        
        return result


class MatchmakingService:
    """Service for managing matchmaking."""
    
    def __init__(
        self,
        player_repo: PlayerRepository,
        player_service: PlayerService,
        match_service: MatchService
    ):
        self.player_repo = player_repo
        self.player_service = player_service
        self.match_service = match_service
        self.invite_strategy = InviteMatchStrategy(player_repo)
        self.random_strategy = RandomMatchStrategy(player_repo)
    
    def send_invitation(self, from_player: Player, to_username: str) -> Tuple[bool, str]:
        """Send match invitation."""
        to_player = self.player_service.get_player_by_username(to_username)
        
        if not to_player:
            return False, f"Player '{to_username}' not found"
        
        valid, msg = self.invite_strategy.validate_invitation(from_player, to_player)
        if not valid:
            return False, msg
        
        return True, f"Invitation sent to {to_username}"
    
    def create_invite_match(self, player1: Player, player2: Player) -> Optional[Match]:
        """Create invite match between two players."""
        match = self.match_service.create_match("INVITE", [player1, player2])
        return match
    
    def find_random_match(self, player: Player) -> Optional[List[Player]]:
        """Find random match for player."""
        matched = self.random_strategy.find_match(player)
        return matched
    
    def create_random_match(self, players: List[Player]) -> Optional[Match]:
        """Create random match."""
        if len(players) < 2:
            return None
        match = self.match_service.create_match("RANDOM", players)
        return match

