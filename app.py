"""
Tournament Seeding Web Service

FastAPI application for USTA tournament player seeding
"""

import logging
from typing import Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, HttpUrl
from pathlib import Path

from scrapers.tournament_scraper import TournamentScraper
from services.ranking_service import RankingService
from services.seeding_service import SeedingService
from models.tournament import Tournament, Event
from models.player import RankedPlayer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Tournament Seeding Service",
    description="USTA tournament player seeding and ranking service",
    version="1.0.0"
)

# Initialize services
logger.info("Initializing services...")
ranking_service = RankingService()
seeding_service = SeedingService(ranking_service)
logger.info("Services initialized successfully")

# In-memory storage for tournaments (replace with database in production)
tournaments_db: Dict[str, Tournament] = {}

# In-memory cache for scraped players data
# Key: players_url, Value: dict with 'timestamp', 'players', 'players_by_event'
players_cache: Dict[str, Dict] = {}


# Request/Response models
class ScrapeRequest(BaseModel):
    """Request to scrape a tournament"""
    url: HttpUrl


class SeedingRequest(BaseModel):
    """Request to generate seeding for an event"""
    player_names: List[str]


class PlayersPageRequest(BaseModel):
    """Request to scrape players from tournament players page"""
    url: HttpUrl


class AutoSeedRequest(BaseModel):
    """Request to automatically scrape and seed tournament"""
    players_url: HttpUrl
    force_refresh: bool = False  # If True, bypass cache and re-scrape


class SeedingResponse(BaseModel):
    """Response with seeded players"""
    event_name: str
    total_players: int
    ranked_players: int
    unranked_players: int
    seeding: List[Dict]


# API Endpoints

@app.get("/")
async def root():
    """Root endpoint - serve the web interface"""
    html_path = Path(__file__).parent / "static" / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text())
    return {"message": "Tournament Seeding Service API", "docs": "/docs"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    stats = ranking_service.get_statistics()
    return {
        "status": "healthy",
        "ranking_data": stats
    }


@app.post("/api/tournament/scrape")
async def scrape_tournament(request: ScrapeRequest):
    """
    Scrape a tournament page and extract all information

    Args:
        request: ScrapeRequest with tournament URL

    Returns:
        Tournament information
    """
    try:
        logger.info(f"Received scrape request for: {request.url}")

        # Scrape the tournament
        scraper = TournamentScraper()
        tournament = scraper.scrape_tournament(str(request.url))

        # Store in database
        tournaments_db[tournament.id] = tournament

        logger.info(f"Successfully scraped tournament {tournament.id}")

        return {
            "status": "success",
            "tournament": tournament.dict()
        }

    except Exception as e:
        logger.error(f"Error scraping tournament: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tournament/{tournament_id}")
async def get_tournament(tournament_id: str):
    """
    Get tournament details by ID

    Args:
        tournament_id: Tournament ID

    Returns:
        Tournament information
    """
    if tournament_id not in tournaments_db:
        raise HTTPException(status_code=404, detail="Tournament not found")

    return tournaments_db[tournament_id].dict()


@app.get("/api/tournament/{tournament_id}/events")
async def get_tournament_events(tournament_id: str):
    """
    Get all events for a tournament

    Args:
        tournament_id: Tournament ID

    Returns:
        List of events
    """
    if tournament_id not in tournaments_db:
        raise HTTPException(status_code=404, detail="Tournament not found")

    tournament = tournaments_db[tournament_id]
    return {
        "tournament_id": tournament_id,
        "tournament_name": tournament.name,
        "events": [event.dict() for event in tournament.events]
    }


@app.post("/api/tournament/{tournament_id}/events/{event_id}/seeding")
async def generate_seeding(
    tournament_id: str,
    event_id: str,
    request: SeedingRequest
):
    """
    Generate seeding list for an event

    Args:
        tournament_id: Tournament ID
        event_id: Event ID
        request: SeedingRequest with player names

    Returns:
        Seeded player list
    """
    try:
        # Get tournament and event
        if tournament_id not in tournaments_db:
            raise HTTPException(status_code=404, detail="Tournament not found")

        tournament = tournaments_db[tournament_id]
        event = None
        for e in tournament.events:
            if e.id == event_id:
                event = e
                break

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        logger.info(f"Generating seeding for event: {event.name}")

        # Generate seeding
        seeded_players = seeding_service.generate_seeding(
            event=event,
            player_names=request.player_names
        )

        # Get summary
        summary = seeding_service.get_seeding_summary(seeded_players)

        # Prepare response
        seeding_list = []
        for player in seeded_players:
            seeding_list.append({
                "seed": player.seed,
                "name": player.name,
                "national_rank": player.national_rank or "NR",
                "section_rank": player.section_rank or "NR",
                "district_rank": player.district_rank or "NR",
                "total_points": player.total_points or "0",
                "city": player.city or "",
                "state": player.state or "",
                "is_ranked": player.is_ranked
            })

        return SeedingResponse(
            event_name=event.name,
            total_players=summary['total_players'],
            ranked_players=summary['ranked_players'],
            unranked_players=summary['unranked_players'],
            seeding=seeding_list
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating seeding: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/rankings/search")
async def search_player(name: str, gender: str = None, age_division: str = None):
    """
    Search for a player in the rankings

    Args:
        name: Player name
        gender: Optional gender filter (Boys/Girls)
        age_division: Optional age division (12U/14U/16U/18U)

    Returns:
        Player ranking information
    """
    player = ranking_service.find_player(
        name=name,
        gender=gender,
        age_division=age_division
    )

    if not player:
        raise HTTPException(status_code=404, detail="Player not found in rankings")

    return player.dict()


@app.get("/api/rankings/categories")
async def get_categories():
    """
    Get all available ranking categories

    Returns:
        List of categories
    """
    categories = ranking_service.get_all_categories()
    return {"categories": categories}


@app.get("/api/rankings/statistics")
async def get_ranking_statistics():
    """
    Get ranking statistics

    Returns:
        Statistics about loaded rankings
    """
    return ranking_service.get_statistics()


@app.post("/api/tournament/auto-seed")
async def auto_seed_tournament(request: AutoSeedRequest):
    """
    Automatically scrape players and generate seeding for all events

    This endpoint:
    1. Scrapes the tournament players page
    2. Extracts all registered players by event
    3. Generates seeding for each event automatically

    Args:
        request: AutoSeedRequest with players page URL

    Returns:
        Complete seeding for all events
    """
    try:
        from playwright.async_api import async_playwright
        from collections import defaultdict
        import time

        logger.info(f"Auto-seeding tournament from: {request.players_url}")
        cache_key = str(request.players_url)

        # Step 1: Check cache or scrape players
        players_by_event = defaultdict(list)
        all_players = []

        if cache_key in players_cache and not request.force_refresh:
            # Use cached data
            cached_data = players_cache[cache_key]
            all_players = cached_data['players']
            players_by_event = defaultdict(list, cached_data['players_by_event'])
            cache_age = int(time.time() - cached_data['timestamp'])
            logger.info(f"Using cached data ({len(all_players)} players, cache age: {cache_age}s)")
        else:
            # Scrape fresh data
            if request.force_refresh:
                logger.info("Force refresh requested, re-scraping players")
            else:
                logger.info("No cached data found, scraping players")

            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
                page = await context.new_page()

                try:
                    await page.goto(str(request.players_url), wait_until="domcontentloaded", timeout=30000)
                    await page.wait_for_timeout(8000)

                    rows = await page.locator("table tbody tr").all()
                    logger.info(f"Found {len(rows)} table rows")

                    for row in rows:
                        try:
                            cells = await row.locator("td").all()
                            if len(cells) >= 4:
                                name = (await cells[0].inner_text()).strip()
                                event = (await cells[1].inner_text()).strip()
                                location = (await cells[2].inner_text()).strip()
                                gender = (await cells[3].inner_text()).strip()

                                if len(name) == 1:  # Skip alphabet headers
                                    continue

                                player_data = {
                                    'name': name,
                                    'event': event,
                                    'location': location,
                                    'gender': gender
                                }
                                all_players.append(player_data)
                                # Store player with gender info
                                players_by_event[event].append({'name': name, 'gender': gender})
                        except:
                            continue

                finally:
                    await browser.close()

            logger.info(f"Extracted {len(all_players)} players across {len(players_by_event)} events")

            # Save to cache
            players_cache[cache_key] = {
                'timestamp': time.time(),
                'players': all_players,
                'players_by_event': dict(players_by_event)
            }
            logger.info(f"Saved to cache: {cache_key}")

        # Step 2: Generate seeding for each event
        seeding_results = {}

        for event_name, player_list in players_by_event.items():
            logger.info(f"Generating seeding for: {event_name} ({len(player_list)} players)")

            # Parse event criteria from name
            criteria = {
                'age_division': None,
                'gender': None
            }

            # Extract age division from event name
            import re
            age_match = re.search(r'(\d{2})\s*&?\s*under', event_name, re.IGNORECASE)
            if age_match:
                criteria['age_division'] = f"{age_match.group(1)}U"

            # Determine gender (Mixed events will search both)
            if 'boys' in event_name.lower():
                criteria['gender'] = 'Boys'
            elif 'girls' in event_name.lower():
                criteria['gender'] = 'Girls'
            # For mixed events, leave as None to search all

            # Match players with rankings
            seeded_players = []

            for player_info in player_list:
                player_name = player_info['name']
                player_gender = player_info['gender']  # 'M' or 'F'
                # Convert "LASTNAME, Firstname" to "Firstname Lastname"
                if ',' in player_name:
                    parts = player_name.split(',', 1)
                    if len(parts) == 2:
                        lastname = parts[0].strip()
                        firstname = parts[1].strip()
                        normalized_name = f"{firstname} {lastname}"
                    else:
                        normalized_name = player_name
                else:
                    normalized_name = player_name

                player = ranking_service.find_player(
                    name=normalized_name,
                    gender=criteria['gender'],
                    age_division=criteria['age_division']
                )

                if player:
                    seeded_players.append({
                        'name': player.name,
                        'original_name': player_name,
                        'gender': player_gender,
                        'national_rank': player.national_rank,
                        'section_rank': player.section_rank,
                        'district_rank': player.district_rank,
                        'total_points': player.total_points,
                        'city': player.city,
                        'state': player.state,
                        'is_ranked': True
                    })
                else:
                    seeded_players.append({
                        'name': player_name,
                        'original_name': player_name,
                        'gender': player_gender,
                        'national_rank': None,
                        'section_rank': None,
                        'district_rank': None,
                        'total_points': None,
                        'city': None,
                        'state': None,
                        'is_ranked': False
                    })

            # Sort by gender first, then ranking
            def get_rank_value(rank_str):
                if not rank_str:
                    return 999999
                try:
                    return int(rank_str)
                except:
                    return 999999

            # Sort: Girls first, then Boys, within each group by ranking
            seeded_players.sort(key=lambda p: (
                0 if p['gender'] == 'F' else 1,  # Girls first
                not p['is_ranked'],  # Ranked players before unranked
                get_rank_value(p['national_rank']),
                get_rank_value(p['section_rank']),
                get_rank_value(p['district_rank']),
                p['original_name']  # Use original name for final sort
            ))

            # Assign seed numbers - restart numbering for each gender
            current_gender = None
            seed_counter = 0
            for player in seeded_players:
                if player['gender'] != current_gender:
                    current_gender = player['gender']
                    seed_counter = 1
                else:
                    seed_counter += 1
                player['seed'] = seed_counter

            seeding_results[event_name] = {
                'total_players': len(seeded_players),
                'ranked_players': sum(1 for p in seeded_players if p['is_ranked']),
                'unranked_players': sum(1 for p in seeded_players if not p['is_ranked']),
                'seeding': seeded_players
            }

        return {
            'status': 'success',
            'players_url': str(request.players_url),
            'total_players': len(all_players),
            'total_events': len(players_by_event),
            'events': seeding_results
        }

    except Exception as e:
        logger.error(f"Error in auto-seed: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/tournament/scrape-players")
async def scrape_players_page(request: PlayersPageRequest):
    """
    Scrape registered players from tournament players page

    Args:
        request: PlayersPageRequest with players page URL

    Returns:
        Players organized by event
    """
    try:
        from playwright.async_api import async_playwright
        from collections import defaultdict

        logger.info(f"Scraping players from: {request.url}")

        players_by_event = defaultdict(list)
        all_players = []

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()

            try:
                # Navigate to page
                await page.goto(str(request.url), wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(8000)  # Wait for dynamic content

                # Find all table rows
                rows = await page.locator("table tbody tr").all()
                logger.info(f"Found {len(rows)} table rows")

                for row in rows:
                    try:
                        # Get all cells in the row
                        cells = await row.locator("td").all()

                        if len(cells) >= 4:
                            # Extract data
                            name = (await cells[0].inner_text()).strip()
                            event = (await cells[1].inner_text()).strip()
                            location = (await cells[2].inner_text()).strip()
                            gender = (await cells[3].inner_text()).strip()

                            # Skip alphabet headers (single letter rows)
                            if len(name) == 1:
                                continue

                            # Create player entry
                            player_data = {
                                'name': name,
                                'event': event,
                                'location': location,
                                'gender': gender
                            }

                            all_players.append(player_data)
                            players_by_event[event].append(name)

                    except Exception as e:
                        continue

                logger.info(f"Extracted {len(all_players)} players across {len(players_by_event)} events")

            finally:
                await browser.close()

        return {
            "status": "success",
            "total_players": len(all_players),
            "total_events": len(players_by_event),
            "players": all_players,
            "players_by_event": dict(players_by_event)
        }

    except Exception as e:
        logger.error(f"Error scraping players page: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Mount static files directory
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
