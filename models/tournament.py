"""Tournament data models"""

from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class AcceptanceCriteria(BaseModel):
    """Player acceptance criteria for an event"""
    age_min: Optional[int] = None
    age_max: Optional[int] = None
    age_division: Optional[str] = None  # e.g., "12U", "14U", "16U", "18U"
    gender: Optional[str] = None  # "M" or "F"
    skill_level: Optional[str] = None
    geographic_restriction: Optional[str] = None
    ranking_requirement: Optional[str] = None


class Event(BaseModel):
    """Tournament event/division"""
    id: str = Field(default_factory=lambda: str(datetime.now().timestamp()))
    name: str
    draw_size: Optional[int] = None
    acceptance_criteria: AcceptanceCriteria
    registered_players: List[str] = Field(default_factory=list)  # Player names


class Tournament(BaseModel):
    """Tournament information"""
    id: str
    name: str
    url: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    venue: Optional[str] = None
    events: List[Event] = Field(default_factory=list)
    scraped_at: datetime = Field(default_factory=datetime.now)
