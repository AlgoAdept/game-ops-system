"""Factory pattern for creating Match objects."""
from abc import ABC, abstractmethod
from typing import List
from datetime import datetime
from src.models.entities import Match, Player


class MatchFactory(ABC):
    """Abstract factory for creating matches."""
    
    @abstractmethod
    def create_match(self, players: List[Player]) -> Match:
        """Create a match of specific type."""
        pass


class InviteMatchFactory(MatchFactory):
    """Factory for creating invite-based matches."""
    
    def create_match(self, players: List[Player]) -> Match:
        """Create invite match."""
        match = Match(
            match_type="INVITE",
            status="CREATED",
            created_at=datetime.now()
        )
        return match


class RandomMatchFactory(MatchFactory):
    """Factory for creating random matches."""
    
    def create_match(self, players: List[Player]) -> Match:
        """Create random match."""
        match = Match(
            match_type="RANDOM",
            status="CREATED",
            created_at=datetime.now()
        )
        return match


class MatchFactoryProvider:
    """Provider to get appropriate factory."""
    
    _factories = {
        "INVITE": InviteMatchFactory(),
        "RANDOM": RandomMatchFactory()
    }
    
    @classmethod
    def get_factory(cls, match_type: str) -> MatchFactory:
        """Get factory for match type."""
        if match_type not in cls._factories:
            raise ValueError(f"Unknown match type: {match_type}")
        return cls._factories[match_type]
