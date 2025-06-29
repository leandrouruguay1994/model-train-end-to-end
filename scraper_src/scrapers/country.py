import json
import os
from datetime import datetime, date
from typing import Dict, List
import sys
import io
import pandas as pd
from pathlib import Path
sys.path.append(os.getcwd())

from urllib.parse import urljoin
from playwright.sync_api import Page, sync_playwright
import requests
import shutil

from dotenv import load_dotenv
from scraper_src.scraper_utils.utils import parse_population
from scraper_src.settings import custom_logger, load_settings
from scraper_src.structs import Country, CountryDetails, StorageType
from scraper_src.connectors.s3_client import S3Client

load_dotenv()

VALID_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]


class CountryScraper:
    def __init__(self, output_dir: str = "data/scraped_data") -> None:

        self.logger = custom_logger(self.__class__.__name__)

        # Load storage configuration
        storage_config = load_settings("Storage")
        self.storage_type = StorageType(storage_config["Type"])

        # Initialize S3 client if using S3 storage
        if self.storage_type == StorageType.S3:
            self.s3_client = S3Client(
                bucket_name=storage_config["S3"]["Bucket"],
                region_name=storage_config["S3"]["Region"],
            )


        # Set up directories for storing scraped data
        self.output_dir = output_dir
        self.images_dir = os.path.join(self.output_dir, "images")
        self.countries_dir = os.path.join(self.output_dir, "countries")

        # Create necessary directories if they don't exist
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.images_dir, exist_ok=True)
        os.makedirs(self.countries_dir, exist_ok=True)

        # Keep track of processed countries to avoid duplicates
        self.processed_countries = set()
        self._load_processed_countries()

        # Initialize counters for processed countries
        self.countries_processed = len(self.processed_countries)

        self.logger.info(
            "CountryScraper initialized. Output directory: %s", self.output_dir
        )

    def _load_processed_countries(self) -> None:

        if self.storage_type == StorageType.S3:
            try:
                # List all objects in the properties directory
                response = self.s3_client.s3_client.list_objects_v2(
                    Bucket=self.s3_client.bucket_name, Prefix=f"{self.countries_dir}/"
                )

                if "Contents" in response:
                    for obj in response["Contents"]:
                        if obj["Key"].endswith(".jsonl"):
                            country_id = os.path.basename(obj["Key"]).replace(
                                ".jsonl", ""
                            )
                            self.processed_countries.add(country_id)
            except Exception as e:
                self.logger.error(
                    f"Error loading processed properties from S3: {str(e)}"
                )
        else:
            for filename in os.listdir(self.countries_dir):
                if filename.endswith(".jsonl"):
                    country_id = filename.replace(".jsonl", "")
                    self.processed_countries.add(country_id)
            self.logger.info(
                f"Found {len(self.processed_countries)} previously processed countries"
            )

    def run(self, base_url: str, validation_url: str, reset=False) -> None:

        self.logger.info("Starting scraper run")

        if reset:
            self.reset_local_storage()
            print("Reseted local storage!")

        # Initialize the browser
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )

            # Open a new page
            page = context.new_page()

            all_countries = ["india", "china", "united-states", "indonesia", "pakistan", "nigeria", "brazil", "bangladesh", "russia", "ethiopia", "mexico", "japan", "egypt", "philippines", "dr-congo", "vietnam", "iran", "turkey", "germany", "thailand", "tanzania", "united-kingdom", "france", "south-africa", "italy", "kenya", "myanmar", "colombia", "south-korea", "sudan", "uganda", "spain", "algeria", "iraq", "argentina", "afghanistan", "yemen", "canada", "angola", "ukraine", "morocco", "poland", "uzbekistan", "malaysia", "mozambique", "ghana", "peru", "saudi-arabia", "madagascar", "ivory-coast", "cameroon", "nepal", "venezuela", "niger", "australia", "north-korea", "syria", "mali", "burkina-faso", "sri-lanka", "taiwan", "malawi", "zambia", "chad", "kazakhstan", "chile", "somalia", "senegal", "romania", "guatemala", "netherlands", "ecuador", "cambodia", "zimbabwe", "guinea", "benin", "rwanda", "burundi", "bolivia", "tunisia", "south-sudan", "haiti", "belgium", "jordan", "dominican-republic", "united-arab-emirates", "honduras", "cuba", "tajikistan", "papua-new-guinea", "sweden", "czech-republic", "portugal", "azerbaijan", "greece", "togo", "hungary", "israel", "austria", "belarus", "switzerland", "sierra-leone", "laos", "turkmenistan", "libya", "hong-kong", "kyrgyzstan", "paraguay", "nicaragua", "bulgaria", "serbia", "republic-of-the-congo", "el-salvador", "denmark", "singapore", "lebanon", "liberia", "finland", "norway", "palestine", "central-african-republic", "oman", "slovakia", "mauritania", "ireland", "new-zealand", "costa-rica", "kuwait", "panama", "croatia", "georgia", "eritrea", "mongolia", "uruguay", "puerto-rico", "bosnia-and-herzegovina", "qatar", "namibia", "moldova", "armenia", "jamaica", "lithuania", "gambia", "albania", "gabon", "botswana", "lesotho", "guinea-bissau", "slovenia", "equatorial-guinea", "latvia", "north-macedonia", "bahrain", "trinidad-and-tobago", "timor-leste", "cyprus", "estonia", "mauritius", "eswatini", "djibouti", "fiji", "comoros", "reunion", "solomon-islands", "guyana", "bhutan", "macau", "luxembourg", "suriname", "montenegro", "western-sahara", "malta", "maldives", "cape-verde", "brunei", "belize", "bahamas", "iceland", "guadeloupe", "martinique", "mayotte", "vanuatu", "french-guiana", "new-caledonia", "barbados", "french-polynesia", "sao-tome-and-principe", "samoa", "curacao", "saint-lucia", "guam", "kiribati", "seychelles", "grenada", "micronesia", "aruba", "jersey", "tonga", "saint-vincent-and-the-grenadines", "antigua-and-barbuda", "united-states-virgin-islands", "isle-of-man", "andorra", "cayman-islands", "dominica", "bermuda", "guernsey", "faroe-islands", "greenland", "saint-kitts-and-nevis", "turks-and-caicos-islands", "american-samoa", "sint-maarten", "northern-mariana-islands", "liechtenstein", "gibraltar", "british-virgin-islands", "monaco", "marshall-islands", "san-marino", "saint-martin", "palau", "anguilla", "cook-islands", "nauru", "saint-barthelemy", "wallis-and-futuna", "tuvalu", "saint-pierre-and-miquelon", "montserrat", "falkland-islands", "tokelau", "niue", "vatican-city"]
            all_country_data = []

            for country_id, country in enumerate(all_countries):

                if country in self.processed_countries:
                    self.logger.info(
                        f"Skipping already processed country {country} ({self.countries_processed}/{self.max_countries})"
                    )
                    continue

                self.processed_countries.add(country)
                
                page_url = f"{base_url}/{country}"
                print(page_url)
                self.logger.info(f"Processing country {country}, URL: {page_url}")
                
                try:
                    # Navigate to the page
                    page.goto(page_url)

                    country_obj = Country(
                        id=country_id,
                        name=country,
                        link=page_url,
                        images=[],
                        details=None,
                    )

                    country_data = self._process_country(page, country_obj)
                    if country_data:
                        all_country_data.extend(country_data)

                    self.logger.info(
                        f"Processed {self.countries_processed}/{len(all_countries)} countries"
                    )

                except Exception as e:
                    self.logger.error(f"Error processing country {page_url}: {str(e)}")
                    continue
            
            self.save_to_csv(all_country_data)
            self.logger.info("Finished processing all countries")
            browser.close()

    def _process_country(self, page: Page, country: Country) -> None:
            
        try:
            # Find the hidden element that contains our image URLs
            image_element = page.locator("div.mb-4.flex.items-start img")
            if not image_element.count():
                raise ValueError("Could not find image inside container (div.mb-4.flex.items-start)")

            # Get the images from the value attribute (comma-separated URLs)
            image_urls_string = image_element.first.get_attribute("src")
            if not image_urls_string:
                raise ValueError("Image element found but src attribute is empty")

            # Split the comma-separated URLs into a list
            img_url = urljoin(page.url, image_urls_string)

            img_urls = []
            img_urls.append(img_url)

            self.logger.debug(
                "Successfully extracted %d image URLs from country page", len(img_urls)
            )

        except Exception as e:
            self.logger.error("Error retrieving image URLs: %s", str(e))
        
        try:
            population_elements = page.locator("div.m-0.mb-2.text-lg.font-bold.sm\\:text-2xl.lg\\:text-3xl").all()
            growth_container = page.locator("div.flex.flex-row.items-center.gap-2")
            population_clock = page.locator("div.font-sans.text-xl.font-semibold.md\\:text-2xl").all()
            population_clock_values = []

            for idx, element in enumerate(population_clock):
                try:
                    # Esperar explícitamente hasta que el <span> esté visible (opcional, puede reducir errores)
                    span_locator = element.locator("span")
                    span_locator.wait_for(timeout=5000)  # espera hasta 5s por el <span>

                    # Extraer el número
                    number_str = span_locator.text_content().strip().replace(",", "")
                    number = int(number_str)

                    # Detectar si es negativo por el SVG
                    polyline_locator = element.locator("polyline")
                    if polyline_locator.count() > 0:
                        polyline_points = polyline_locator.first.get_attribute("points")
                        if polyline_points == "22 17 13.5 8.5 8.5 13.5 2 7":
                            number *= -1

                    population_clock_values.append(number)

                except Exception as e:
                    print(f"[{idx}] Error procesando valor: {e}")
                    continue
            
            growth_spans = growth_container.locator("span").all()
            growth_absolute = growth_spans[0].text_content().strip() 
            growth_percent = growth_spans[1].text_content().strip().replace('%', '').replace('(', '').replace(')', '')

            population_details = [element.text_content() for element in population_elements]

            country.details = CountryDetails(
                total_pop=parse_population(population_details[0]),
                rank=int(population_details[1]),
                density=float(population_details[2].replace(',', '')),
                annual_growth=parse_population(growth_absolute),
                porcentage_growth=growth_percent,
                birth_per_day=population_clock_values[1],
                death_per_day=population_clock_values[2],
                emigrations_per_day=population_clock_values[3],
                net_change_per_day=population_clock_values[4],
                population_change_2025=population_clock_values[5],
            )

            print(f"country_details: {country.details}")

        except Exception as e:
            self.logger.error("Error retrieving country details: %s", str(e))
            return None

        # Create a directory for the country's images
        country_img_dir = os.path.join(self.images_dir, str(country.id))
        os.makedirs(country_img_dir, exist_ok=True)

        country_data = []

        # Download and save images
        for i, img_url in enumerate(img_urls, 1):
            if any(img_url.endswith(ext) for ext in VALID_IMAGE_EXTENSIONS):
                # Get the image filename
                img_filename = img_url.split("/")[-1]
                if self.storage_type == StorageType.S3:
                    img_path = Path(self.images_dir, country.name, img_filename).as_posix()
                else:
                    img_path = os.path.join(country_img_dir, img_filename)
                    
                self.logger.debug(
                        f"Downloading image {i}/{len(img_urls)} for country {country.name}: {img_filename}"
                    )

                try:
                    img_data = requests.get(img_url).content
                    if self.storage_type == StorageType.S3:
                        img_file = io.BytesIO(img_data)
                        success = self.s3_client.upload_image(
                            file_obj=img_file,
                            key=img_path,
                            content_type=(
                                "image/jpeg"
                                if img_url.endswith((".jpg", ".jpeg"))
                                else "image/png"
                            ),
                        )
                        if not success:
                            raise Exception("Failed to upload image to S3")
                    else:
                        with open(img_path, "wb") as f:
                            f.write(img_data)
                except Exception as e:
                    self.logger.error(f"Failed to download image {img_url}: {str(e)}")
                    continue
                
                image_name = img_url.split("/")[-1]
                growth_pct_str = country.details.porcentage_growth
                try:
                    growth_pct = float(growth_pct_str)
                except ValueError:
                    growth_pct = None

                # Clasificación del crecimiento
                if growth_pct is None:
                    growth_level = "unknown"
                elif growth_pct <= 0:
                    growth_level = "negative"
                elif growth_pct < 1:
                    growth_level = "low"
                elif growth_pct < 2:
                    growth_level = "medium"
                else:
                    growth_level = "high"

                # Prepare data for saving
                row = {
                    "id": country.id,
                    "name": country.name,
                    "image_name": image_name,
                    "total_population": country.details.total_pop,
                    "rank": country.details.rank,
                    "density": country.details.density,
                    "annual_growth": country.details.annual_growth,
                    "porcentage_growth":country.details.porcentage_growth,
                    "birth_per_day": country.details.birth_per_day,
                    "death_per_day": country.details.death_per_day,
                    "emigrations_per_day": country.details.emigrations_per_day,
                    "net_change_per_day": country.details.net_change_per_day,
                    "population_change_2025": country.details.population_change_2025,
                    "growth_level": growth_level,
                    "timestamp": datetime.utcnow().isoformat(),
                    "full_json": json.dumps({
                        "source": "Country-population",
                        "id": country.id,
                        "name": country.name,
                        "link": country.link,
                        "image_path": (
                            f"s3://{self.s3_client.bucket_name}/{img_path}"
                            if self.storage_type == StorageType.S3
                            else img_path
                        ),
                        "image_url": img_url,
                        "total_population": country.details.total_pop,
                        "rank": country.details.rank,
                        "density": country.details.density,
                        "annual_growth": country.details.annual_growth,
                        "porcentage_growth": country.details.porcentage_growth,
                        "birth_per_day": country.details.birth_per_day,
                        "death_per_day": country.details.death_per_day,
                        "emigrations_per_day": country.details.emigrations_per_day,
                        "net_change_per_day": country.details.net_change_per_day,
                        "population_change_2025": country.details.population_change_2025,
                    }, ensure_ascii=False)
                }
                country_data.append(row)

        self.logger.debug("Saving country data to table")
        self.countries_processed += 1
        return country_data

    def save_to_csv(self, data: List[Dict]):

        csv_filename = f"countries_{date.today().isoformat()}.csv"

        if self.storage_type == StorageType.S3:
            csv_key = Path(self.output_dir, csv_filename).as_posix()
            self.logger.debug("Saving global CSV to S3: %s", csv_key)

            try:
                df = pd.DataFrame(data)
                csv_buffer = df.to_csv(index=False, encoding="utf-8")
                success = self.s3_client.save_text(csv_buffer, key=csv_key)

                if success:
                    self.logger.debug("Successfully saved global CSV to S3")
                else:
                    raise Exception("Failed to upload CSV to S3")
            except Exception as e:
                self.logger.error("Failed to save global CSV: %s", str(e))

        else:
            csv_path = os.path.join(self.output_dir, csv_filename)
            self.logger.debug("Saving global CSV to local file: %s", csv_path)

            try:
                df = pd.DataFrame(data)
                df.to_csv(csv_path, index=False, encoding="utf-8")
                self.logger.debug("Successfully saved global CSV")
            except Exception as e:
                self.logger.error("Failed to save global CSV: %s", str(e))

    def reset_local_storage(self):
        """
        Borra completamente los datos locales de países procesados y de imágenes.
        Atención: Esto no borra datos en S3.
        """
        try:
            if self.storage_type == StorageType.S3:
                self.logger.warning("Reset no implementado para S3. Esto solo limpia almacenamiento local.")
                return

            if os.path.exists(self.countries_dir):
                shutil.rmtree(self.countries_dir)
                self.logger.info("Deleted countries directory: %s", self.countries_dir)

            if os.path.exists(self.images_dir):
                shutil.rmtree(self.images_dir)
                self.logger.info("Deleted images directory: %s", self.images_dir)

            # recrea las carpetas vacías
            os.makedirs(self.countries_dir, exist_ok=True)
            os.makedirs(self.images_dir, exist_ok=True)

            # resetea los contadores internos
            self.processed_countries = set()
            self.countries_processed = 0

            self.logger.info("Local storage has been fully reset.")

        except Exception as e:
            self.logger.error("Failed to reset local storage: %s", str(e))