"""AudioEdition - build a running order of MP3 tracks and export it, numbered and tagged."""

from pathlib import Path

APP_NAME = "AudioEdition"
ORG_NAME = "Richmond Talking News"
ORG_DOMAIN = "rtn.org.uk"
HOMEPAGE = "https://github.com/cakeinmilk/AudioEdition"
ISSUES_URL = f"{HOMEPAGE}/issues"
WEBSITE = "https://www.rtn.org.uk/about-us/audioedition"  # AudioEdition's page on RTN's site
RESOURCES = Path(__file__).resolve().parent / "resources"

__version__ = "1.0.0a1"
