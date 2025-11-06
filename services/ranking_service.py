"""
Ranking Service

Loads and queries USTA ranking data from JSON files
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from models.player import RankedPlayer

logger = logging.getLogger(__name__)


class RankingService:
    """Service for loading and querying USTA ranking data"""

    def __init__(self, data_dir: str = "../tournament-ranking/data"):
        self.data_dir = Path(data_dir)
        self.rankings_cache: Dict[str, List[RankedPlayer]] = {}
        self._load_all_rankings()

    def _load_all_rankings(self) -> None:
        """Load all ranking data from JSON files"""
        logger.info(f"Loading ranking data from {self.data_dir}")

        try:
            # Load all available JSON files in the data directory
            files_to_load = sorted(self.data_dir.glob("usta_junior_*.json"))

            if not files_to_load:
                logger.warning(f"No ranking files found in {self.data_dir}")
                return

            logger.info(f"Found {len(files_to_load)} ranking files to load")

            loaded_categories = set()

            for file_path in files_to_load:
                if not file_path.exists():
                    logger.warning(f"File not found: {file_path}")
                    continue

                logger.info(f"Loading rankings from: {file_path}")
                with open(file_path, 'r') as f:
                    data = json.load(f)

                players_data = data.get('players', [])

                # Check if this is a large 12U file that should replace existing data
                if len(players_data) > 1000 and players_data:
                    first_category = players_data[0].get('category')
                    if first_category in ['Boys_12U', 'Girls_12U']:
                        logger.info(f"Loading full {first_category} dataset ({len(players_data)} players)")
                        if first_category in self.rankings_cache:
                            logger.info(f"Replacing existing {first_category} data")
                        self.rankings_cache[first_category] = []
                        loaded_categories.discard(first_category)

                # Track which categories are in this file (to add all players from file)
                categories_in_this_file = set()

                # Load players into cache by category
                for player_data in players_data:
                    player = RankedPlayer(**player_data)
                    category = player.category

                    # Skip if we already loaded this category from a PREVIOUS file
                    if category in loaded_categories:
                        continue

                    # Initialize category if first time seeing it in this file
                    if category not in categories_in_this_file:
                        if category not in self.rankings_cache:
                            self.rankings_cache[category] = []
                        categories_in_this_file.add(category)

                    self.rankings_cache[category].append(player)

                # Mark categories from this file as loaded
                loaded_categories.update(categories_in_this_file)

            # Sort each category by national rank
            for category in self.rankings_cache:
                self.rankings_cache[category].sort(
                    key=lambda p: int(p.national_rank) if p.national_rank and p.national_rank.isdigit() else 999999
                )

            total_players = sum(len(players) for players in self.rankings_cache.values())
            logger.info(f"Loaded {total_players} players across {len(self.rankings_cache)} categories")
            for category, players in sorted(self.rankings_cache.items()):
                logger.info(f"  {category}: {len(players)} players")

        except Exception as e:
            logger.error(f"Error loading rankings: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())

    def find_player(self, name: str, gender: Optional[str] = None,
                   age_division: Optional[str] = None) -> Optional[RankedPlayer]:
        """
        Find a player by name and optional filters

        Args:
            name: Player name
            gender: Gender filter ("Boys" or "Girls")
            age_division: Age division filter ("12U", "14U", "16U", "18U")

        Returns:
            RankedPlayer if found, None otherwise
        """
        name_normalized = name.strip().lower()

        # Build category filter
        categories = self._get_matching_categories(gender, age_division)

        # Search in matching categories
        for category in categories:
            if category in self.rankings_cache:
                for player in self.rankings_cache[category]:
                    if player.name.strip().lower() == name_normalized:
                        logger.info(f"Found player: {player.name} in {category} - Rank #{player.national_rank}")
                        return player

        # If not found in specific categories, search all
        if gender or age_division:
            logger.info(f"Player '{name}' not found in {categories}, searching all categories")
            for category, players in self.rankings_cache.items():
                for player in players:
                    if player.name.strip().lower() == name_normalized:
                        logger.info(f"Found player: {player.name} in {category} - Rank #{player.national_rank}")
                        return player

        logger.info(f"Player '{name}' not found in rankings")
        return None

    def _get_matching_categories(self, gender: Optional[str],
                                 age_division: Optional[str]) -> List[str]:
        """Get list of category keys matching the filters"""
        categories = []

        gender_values = ['Boys', 'Girls'] if not gender else [gender]
        age_values = ['12U', '14U', '16U', '18U'] if not age_division else [age_division]

        for g in gender_values:
            for a in age_values:
                categories.append(f"{g}_{a}")

        return categories

    def get_category_rankings(self, gender: str, age_division: str) -> List[RankedPlayer]:
        """
        Get all rankings for a specific category

        Args:
            gender: "Boys" or "Girls"
            age_division: "12U", "14U", "16U", or "18U"

        Returns:
            List of ranked players in that category
        """
        category = f"{gender}_{age_division}"
        return self.rankings_cache.get(category, [])

    def get_all_categories(self) -> List[str]:
        """Get list of all available categories"""
        return list(self.rankings_cache.keys())

    def get_statistics(self) -> Dict:
        """Get ranking statistics"""
        return {
            'total_categories': len(self.rankings_cache),
            'categories': {
                category: len(players)
                for category, players in self.rankings_cache.items()
            },
            'total_players': sum(len(players) for players in self.rankings_cache.values())
        }
