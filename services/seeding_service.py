"""
Seeding Service

Matches tournament players with rankings and generates seeding lists
"""

import logging
from typing import List, Optional
from models.player import RankedPlayer, Player
from models.tournament import Event
from services.ranking_service import RankingService

logger = logging.getLogger(__name__)


class SeedingService:
    """Service for generating tournament seeding lists"""

    def __init__(self, ranking_service: RankingService):
        self.ranking_service = ranking_service

    def generate_seeding(self, event: Event, player_names: List[str]) -> List[RankedPlayer]:
        """
        Generate seeding list for an event

        Args:
            event: Tournament event with acceptance criteria
            player_names: List of registered player names

        Returns:
            List of RankedPlayer objects sorted by seeding order
        """
        logger.info(f"Generating seeding for event: {event.name}")
        logger.info(f"Number of players: {len(player_names)}")

        # Get event criteria
        criteria = event.acceptance_criteria
        gender = self._normalize_gender(criteria.gender)
        age_division = criteria.age_division

        logger.info(f"Event criteria - Gender: {gender}, Age: {age_division}")

        # Match players with rankings
        ranked_players = []
        unranked_players = []

        for player_name in player_names:
            player = self.ranking_service.find_player(
                name=player_name,
                gender=gender,
                age_division=age_division
            )

            if player:
                ranked_players.append(player)
            else:
                # Create unranked player
                unranked_player = RankedPlayer(
                    name=player_name,
                    is_ranked=False
                )
                unranked_players.append(unranked_player)

        logger.info(f"Found rankings for {len(ranked_players)} players")
        logger.info(f"Unranked players: {len(unranked_players)}")

        # Sort ranked players by seeding criteria
        seeded_players = self._apply_seeding_order(ranked_players)

        # Append unranked players at the end
        seeded_players.extend(unranked_players)

        # Assign seed numbers
        for i, player in enumerate(seeded_players, start=1):
            player.seed = i

        return seeded_players

    def _apply_seeding_order(self, players: List[RankedPlayer]) -> List[RankedPlayer]:
        """
        Apply USTA seeding criteria to order players

        USTA Seeding Order:
        1. National ranking (primary)
        2. Section ranking (secondary, if national ranks are equal)
        3. District ranking (tertiary, if section ranks are equal)

        Args:
            players: List of ranked players

        Returns:
            Sorted list of players
        """
        def get_rank_value(rank_str: Optional[str]) -> int:
            """Convert rank string to integer, treating None/empty as very large number"""
            if not rank_str or not rank_str.strip():
                return 999999
            try:
                return int(rank_str.strip())
            except (ValueError, AttributeError):
                return 999999

        # Sort by national rank (primary), section rank (secondary), district rank (tertiary)
        sorted_players = sorted(
            players,
            key=lambda p: (
                get_rank_value(p.national_rank),
                get_rank_value(p.section_rank),
                get_rank_value(p.district_rank),
                p.name  # Alphabetical as final tiebreaker
            )
        )

        return sorted_players

    def _normalize_gender(self, gender: Optional[str]) -> Optional[str]:
        """
        Normalize gender string to match ranking data format

        Args:
            gender: Gender string (e.g., "M", "F", "Male", "Female", "Boys", "Girls")

        Returns:
            Normalized gender string ("Boys" or "Girls")
        """
        if not gender:
            return None

        gender_lower = gender.lower().strip()

        if gender_lower in ['m', 'male', 'boy', 'boys']:
            return 'Boys'
        elif gender_lower in ['f', 'female', 'girl', 'girls']:
            return 'Girls'

        # If already in correct format
        if gender in ['Boys', 'Girls']:
            return gender

        logger.warning(f"Unknown gender format: {gender}")
        return gender

    def get_seeding_summary(self, seeded_players: List[RankedPlayer]) -> dict:
        """
        Generate summary statistics for seeded players

        Args:
            seeded_players: List of seeded players

        Returns:
            Dictionary with summary statistics
        """
        ranked_count = sum(1 for p in seeded_players if p.is_ranked)
        unranked_count = len(seeded_players) - ranked_count

        top_seeds = seeded_players[:8] if len(seeded_players) >= 8 else seeded_players

        return {
            'total_players': len(seeded_players),
            'ranked_players': ranked_count,
            'unranked_players': unranked_count,
            'top_8_seeds': [
                {
                    'seed': p.seed,
                    'name': p.name,
                    'national_rank': p.national_rank,
                    'is_ranked': p.is_ranked
                }
                for p in top_seeds
            ]
        }
