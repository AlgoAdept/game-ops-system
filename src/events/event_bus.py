"""Event system using Observer pattern for event-driven architecture."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Type
from src.models.entities import Match


@dataclass
class Event(ABC):
    """Base event class."""
    event_id: str
    timestamp: datetime
    
    @abstractmethod
    def get_event_type(self) -> str:
        pass


@dataclass
class MatchEndedEvent(Event):
    """Event fired when a match ends."""
    match: Match
    
    def get_event_type(self) -> str:
        return "MATCH_ENDED"


@dataclass
class PlayerRegisteredEvent(Event):
    """Event fired when a player is registered."""
    player_id: str
    username: str
    
    def get_event_type(self) -> str:
        return "PLAYER_REGISTERED"


@dataclass
class SuspiciousPlayerDetectedEvent(Event):
    """Event fired when suspicious player is detected."""
    player_id: str
    reason: str
    severity: str
    
    def get_event_type(self) -> str:
        return "SUSPICIOUS_PLAYER_DETECTED"


class EventObserver(ABC):
    """Observer interface for events."""
    
    @abstractmethod
    def update(self, event: Event):
        """Update observer with event."""
        pass


class EventBus:
    """Event bus managing observer pattern - Singleton."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._observers: Dict[str, List[EventObserver]] = {}
        return cls._instance
    
    def subscribe(self, event_type: str, observer: EventObserver):
        """Subscribe observer to event type."""
        if event_type not in self._observers:
            self._observers[event_type] = []
        self._observers[event_type].append(observer)
    
    def unsubscribe(self, event_type: str, observer: EventObserver):
        """Unsubscribe observer from event type."""
        if event_type in self._observers:
            self._observers[event_type].remove(observer)
    
    def publish(self, event: Event):
        """Publish event to all subscribers."""
        event_type = event.get_event_type()
        if event_type in self._observers:
            for observer in self._observers[event_type]:
                observer.update(event)


def get_event_bus() -> EventBus:
    """Get event bus singleton."""
    return EventBus()
