"""Matchmaking strategies using Strategy Pattern."""
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple
from src.models.entities import Player, Match
from src.repositories.repositories import PlayerRepository


class MatchmakingStrategy(ABC):
    """Abstract base class for matchmaking strategies."""
    
    @abstractmethod
    def find_match(self, player: Player) -> Optional[List[Player]]:
        """Find compatible players for matching."""
        pass


class InviteMatchStrategy(MatchmakingStrategy):
    """Invite-based matchmaking strategy."""
    
    def __init__(self, player_repo: PlayerRepository):
        self.player_repo = player_repo
    
    def find_match(self, player: Player) -> Optional[List[Player]]:
        """
        For invite strategy, caller manually specifies opponent.
        This method validates if invitation is possible.
        """
        # Invite strategy doesn't auto-find matches
        # It requires explicit player selection
        return None
    
    def validate_invitation(self, from_player: Player, to_player: Player) -> Tuple[bool, str]:
        """Validate if invitation is possible."""
        if from_player.suspicious_flag:
            return False, "You are flagged as suspicious"
        
        if to_player.suspicious_flag:
            return False, "Target player is flagged as suspicious"
        
        if from_player.player_id == to_player.player_id:
            return False, "Cannot invite yourself"
        
        return True, "Invitation valid"


class RandomMatchStrategy(MatchmakingStrategy):
    """Random matchmaking using skill-based matching with relaxation."""
    
    def __init__(self, player_repo: PlayerRepository):
        self.player_repo = player_repo
    
    def find_match(self, player: Player) -> Optional[List[Player]]:
        """Find compatible players for random matching."""
        candidates = self.player_repo.read_non_suspicious()
        
        # Remove self from candidates
        candidates = [p for p in candidates if p.player_id != player.player_id]
        
        if not candidates:
            return None
        
        # Try to match using relaxation strategy
        matched = self._match_with_relaxation(player, candidates)
        return matched if matched else None
    
    def _match_with_relaxation(self, player: Player, candidates: List[Player]) -> Optional[List[Player]]:
        """
        Match with relaxation strategy:
        1. Same region + similar skill (±5)
        2. Same region + skill ±10
        3. Nearby region + skill ±15
        4. Any region + skill ±20
        """
        
        # Priority 1: Same region, skill ±5
        match = self._find_by_criteria(
            player, candidates,
            region_match=True,
            skill_range=5
        )
        if match:
            return match
        
        # Priority 2: Same region, skill ±10
        match = self._find_by_criteria(
            player, candidates,
            region_match=True,
            skill_range=10
        )
        if match:
            return match
        
        # Priority 3: Similar ping, skill ±15
        match = self._find_by_criteria(
            player, candidates,
            region_match=False,
            skill_range=15,
            ping_range=50
        )
        if match:
            return match
        
        # Priority 4: Any match with skill ±20
        match = self._find_by_criteria(
            player, candidates,
            region_match=False,
            skill_range=20
        )
        if match:
            return match
        
        return None
    
    def _find_by_criteria(
        self,
        player: Player,
        candidates: List[Player],
        region_match: bool = True,
        skill_range: int = 10,
        ping_range: Optional[int] = None
    ) -> Optional[List[Player]]:
        """Find candidates matching criteria."""
        matches = []
        
        for candidate in candidates:
            # Region check
            if region_match and candidate.region != player.region:
                continue
            
            # Skill range check
            if abs(candidate.skill_rating - player.skill_rating) > skill_range:
                continue
            
            # Ping range check
            if ping_range and abs(candidate.avg_ping - player.avg_ping) > ping_range:
                continue
            
            matches.append(candidate)
        
        # Return first match found (could be randomized for real system)
        if matches:
            return matches[:2]  # Return up to 2 players for duo match
        
        return None
