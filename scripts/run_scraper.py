from scraper_src.scrapers.country import CountryScraper
from scraper_src.settings.settings import load_settings

settings = load_settings(key="WebPage")
scraper = CountryScraper()
scraper.run(
    base_url=settings["BaseUrl"],
    validation_url=settings["ValidationUrl"],
    reset=False
)