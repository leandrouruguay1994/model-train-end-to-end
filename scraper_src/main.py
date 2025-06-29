from scraper_src.scrapers.country import CountryScraper
from scraper_src.settings.settings import load_settings
from scraper_src.settings.logger import custom_logger
from dotenv import load_dotenv

load_dotenv()

logger = custom_logger("Main")


if __name__ == "__main__":

    # Set the settings
    settings = load_settings(key="WebPage")
    BASE_URL = settings["BaseUrl"]
    VALIDATION_URL = settings["ValidationUrl"]

    # Initialize the scraper
    scraper = CountryScraper()

    # Run the scraper
    scraper.run(
        base_url=BASE_URL,
        validation_url=VALIDATION_URL,
        reset=False
    )
