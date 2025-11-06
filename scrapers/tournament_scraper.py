"""
Tournament Page Scraper

Scrapes USTA tournament pages to extract:
- Tournament details (name, dates, location)
- Events/divisions
- Player acceptance criteria
- Registered players list
"""

import logging
import re
from typing import Dict, List, Optional
from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout
from models.tournament import Tournament, Event, AcceptanceCriteria

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TournamentScraper:
    """Scraper for USTA tournament pages"""

    def __init__(self):
        self.tournament_data: Optional[Tournament] = None

    def scrape_tournament(self, url: str) -> Tournament:
        """
        Scrape a tournament page and extract all relevant information

        Args:
            url: Tournament page URL

        Returns:
            Tournament object with all extracted data
        """
        logger.info(f"Starting tournament scrape for: {url}")

        # Extract tournament ID from URL
        tournament_id = self._extract_tournament_id(url)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            page = context.new_page()

            try:
                # Navigate to tournament page
                logger.info(f"Navigating to {url}")
                page.goto(url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(3000)

                # Extract tournament information
                tournament_name = self._extract_tournament_name(page)
                location = self._extract_location(page)
                dates = self._extract_dates(page)
                venue = self._extract_venue(page, url)
                events = self._extract_events(page)

                # Create tournament object
                self.tournament_data = Tournament(
                    id=tournament_id,
                    name=tournament_name,
                    url=url,
                    location=location,
                    start_date=dates.get('start'),
                    end_date=dates.get('end'),
                    venue=venue,
                    events=events
                )

                logger.info(f"Successfully scraped tournament: {tournament_name}")
                logger.info(f"Found {len(events)} events")

                return self.tournament_data

            except Exception as e:
                logger.error(f"Error scraping tournament: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                raise
            finally:
                try:
                    browser.close()
                except:
                    pass

    def _extract_tournament_id(self, url: str) -> str:
        """Extract tournament ID from URL"""
        # URL format: .../Tournaments/overview/{UUID}
        match = re.search(r'/([A-F0-9-]{36})$', url, re.IGNORECASE)
        if match:
            return match.group(1)
        return url.split('/')[-1]

    def _extract_tournament_name(self, page: Page) -> str:
        """Extract tournament name"""
        try:
            # Try multiple selectors for tournament name
            selectors = [
                "h1",
                "[class*='tournament-name']",
                "[class*='title']",
                "header h1",
                ".header-title"
            ]

            for selector in selectors:
                try:
                    element = page.locator(selector).first
                    if element.is_visible(timeout=3000):
                        name = element.inner_text().strip()
                        if name and len(name) > 3:
                            logger.info(f"Found tournament name: {name}")
                            return name
                except:
                    continue

            logger.warning("Could not find tournament name")
            return "Unknown Tournament"

        except Exception as e:
            logger.error(f"Error extracting tournament name: {str(e)}")
            return "Unknown Tournament"

    def _extract_location(self, page: Page) -> Optional[str]:
        """Extract tournament location"""
        try:
            # Look for location-related text
            selectors = [
                "[class*='location']",
                "[class*='venue']",
                "[class*='address']",
                "text=/.*,\\s*[A-Z]{2}.*/"  # Pattern like "City, ST"
            ]

            for selector in selectors:
                try:
                    element = page.locator(selector).first
                    if element.is_visible(timeout=2000):
                        location = element.inner_text().strip()
                        if location:
                            logger.info(f"Found location: {location}")
                            return location
                except:
                    continue

        except Exception as e:
            logger.warning(f"Could not extract location: {str(e)}")

        return None

    def _extract_dates(self, page: Page) -> Dict[str, Optional[str]]:
        """Extract tournament start and end dates"""
        try:
            # Look for date patterns
            date_pattern = r'\d{1,2}/\d{1,2}/\d{4}'

            # Get page text content
            page_text = page.content()
            dates = re.findall(date_pattern, page_text)

            if len(dates) >= 2:
                logger.info(f"Found dates: {dates[0]} - {dates[1]}")
                return {'start': dates[0], 'end': dates[1]}
            elif len(dates) == 1:
                logger.info(f"Found date: {dates[0]}")
                return {'start': dates[0], 'end': dates[0]}

        except Exception as e:
            logger.warning(f"Could not extract dates: {str(e)}")

        return {'start': None, 'end': None}

    def _extract_venue(self, page: Page, url: str) -> Optional[str]:
        """Extract venue name"""
        try:
            # Try to get from URL first (it's in the path)
            if '/Competitions/' in url:
                venue_part = url.split('/Competitions/')[1].split('/')[0]
                venue = venue_part.replace('-', ' ').title()
                logger.info(f"Extracted venue from URL: {venue}")
                return venue

        except Exception as e:
            logger.warning(f"Could not extract venue: {str(e)}")

        return None

    def _extract_events(self, page: Page) -> List[Event]:
        """Extract events/divisions from the tournament"""
        events = []

        try:
            # Wait for events to load
            page.wait_for_timeout(2000)

            # Try to find events list or navigation
            # Common patterns: tabs, links, buttons with event names
            event_selectors = [
                "a[href*='event']",
                "button:has-text('Boys')",
                "button:has-text('Girls')",
                "[class*='event-list'] a",
                "[class*='division']",
                "nav a"
            ]

            event_elements = []
            for selector in event_selectors:
                try:
                    elements = page.locator(selector).all()
                    if len(elements) > 0:
                        event_elements.extend(elements)
                except:
                    continue

            # Extract event information
            seen_events = set()
            for element in event_elements:
                try:
                    event_text = element.inner_text().strip()

                    # Skip if not an event name or already seen
                    if not event_text or event_text in seen_events or len(event_text) > 100:
                        continue

                    # Parse event criteria from name
                    criteria = self._parse_event_criteria(event_text)

                    # Only add if it looks like a real event
                    if criteria.age_division or criteria.gender:
                        event = Event(
                            name=event_text,
                            acceptance_criteria=criteria,
                            registered_players=[]  # Will be populated later
                        )
                        events.append(event)
                        seen_events.add(event_text)
                        logger.info(f"Found event: {event_text}")

                except Exception as e:
                    continue

            # If no events found through navigation, try to parse from page content
            if not events:
                logger.warning("No events found via navigation, trying content parsing")
                events = self._extract_events_from_content(page)

        except Exception as e:
            logger.error(f"Error extracting events: {str(e)}")

        return events

    def _extract_events_from_content(self, page: Page) -> List[Event]:
        """Extract events by parsing page content"""
        events = []

        try:
            # Common event name patterns
            patterns = [
                r'(Boys|Girls)\s+(12U|14U|16U|18U|12|14|16|18)\s*(Singles|Doubles)?',
                r'(12U|14U|16U|18U)\s+(Boys|Girls)\s*(Singles|Doubles)?',
            ]

            page_text = page.inner_text()

            for pattern in patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                for match in matches:
                    event_name = match.group(0)
                    criteria = self._parse_event_criteria(event_name)

                    event = Event(
                        name=event_name,
                        acceptance_criteria=criteria,
                        registered_players=[]
                    )
                    events.append(event)
                    logger.info(f"Found event from content: {event_name}")

        except Exception as e:
            logger.error(f"Error extracting events from content: {str(e)}")

        return events

    def _parse_event_criteria(self, event_name: str) -> AcceptanceCriteria:
        """Parse acceptance criteria from event name"""
        criteria = AcceptanceCriteria()

        # Gender
        if 'boys' in event_name.lower():
            criteria.gender = 'M'
        elif 'girls' in event_name.lower():
            criteria.gender = 'F'

        # Age division
        age_match = re.search(r'(\d{2})\s*[Uu]', event_name)
        if age_match:
            age = age_match.group(1)
            criteria.age_division = f"{age}U"
            criteria.age_max = int(age)

        return criteria

    def scrape_event_players(self, page: Page, event: Event) -> List[str]:
        """Scrape registered players for a specific event"""
        players = []

        try:
            # This would need to navigate to the event's player list
            # Implementation depends on the actual page structure
            # For now, return empty list as placeholder
            logger.info(f"Scraping players for event: {event.name}")

            # TODO: Implement player list scraping
            # This typically requires:
            # 1. Click on event/draw link
            # 2. Wait for player list to load
            # 3. Extract player names

        except Exception as e:
            logger.error(f"Error scraping event players: {str(e)}")

        return players

    def scrape_players_page(self, url: str) -> Dict[str, List[str]]:
        """
        Scrape the tournament players page and extract all registered players by event

        Args:
            url: Players page URL (e.g., .../Tournaments/players/{ID})

        Returns:
            Dictionary mapping event names to lists of player names
        """
        logger.info(f"Starting players page scrape for: {url}")

        players_by_event = {}

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False)  # Use visible browser for debugging
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            page = context.new_page()

            try:
                # Navigate to players page
                logger.info(f"Navigating to {url}")
                page.goto(url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(5000)  # Wait for dynamic content to load

                # Take screenshot for debugging
                page.screenshot(path="players_page_debug.png")
                logger.info("Screenshot saved to players_page_debug.png")

                # Try to find player listings
                # Look for common selectors
                selectors_to_try = [
                    "[class*='player']",
                    "[class*='participant']",
                    "[class*='entry']",
                    "table tbody tr",
                    "[class*='list'] li",
                    "a[href*='player']",
                ]

                # Get page text to look for player names
                page_text = page.inner_text("body")
                logger.info(f"Page text length: {len(page_text)}")
                logger.info(f"First 500 chars: {page_text[:500]}")

                # Try to find player containers
                for selector in selectors_to_try:
                    try:
                        elements = page.locator(selector).all()
                        if len(elements) > 5:
                            logger.info(f"Found {len(elements)} elements with selector: {selector}")

                            # Extract text from each element
                            for i, element in enumerate(elements[:10]):  # Sample first 10
                                try:
                                    text = element.inner_text().strip()
                                    if text and len(text) < 100:
                                        logger.info(f"  Element {i}: {text}")
                                except:
                                    continue
                            break
                    except Exception as e:
                        continue

                # Try to find event filters or tabs
                event_tabs = page.locator("button, a").filter(has_text=re.compile(r'(Boys|Girls|12U|14U|16U|18U)', re.IGNORECASE)).all()
                logger.info(f"Found {len(event_tabs)} potential event tabs")

                for tab in event_tabs[:5]:  # Sample first 5
                    try:
                        tab_text = tab.inner_text().strip()
                        logger.info(f"  Event tab: {tab_text}")
                    except:
                        continue

            except Exception as e:
                logger.error(f"Error scraping players page: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
            finally:
                try:
                    # Keep browser open for inspection
                    logger.info("Browser kept open for inspection. Press Ctrl+C to close.")
                    page.wait_for_timeout(300000)  # Wait 5 minutes
                except KeyboardInterrupt:
                    logger.info("Closing browser...")
                finally:
                    browser.close()

        return players_by_event
