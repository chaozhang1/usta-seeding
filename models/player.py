"""Player data models"""

from typing import Optional
from pydantic import BaseModel


class Player(BaseModel):
    """Basic player information"""
    name: str
    city: Optional[str] = None
    state: Optional[str] = None
    section: Optional[str] = None
    district: Optional[str] = None


class RankedPlayer(Player):
    """Player with ranking information"""
    national_rank: Optional[str] = None
    section_rank: Optional[str] = None
    district_rank: Optional[str] = None
    total_points: Optional[str] = None
    singles_points: Optional[str] = None
    doubles_points: Optional[str] = None
    bonus_points: Optional[str] = None
    category: Optional[str] = None
    gender: Optional[str] = None
    age_division: Optional[str] = None
    publish_date: Optional[str] = None

    # Seeding information
    seed: Optional[int] = None
    is_ranked: bool = True
