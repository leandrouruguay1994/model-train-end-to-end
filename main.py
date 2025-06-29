from fastapi import FastAPI, Query
from fastapi.responses import RedirectResponse
import boto3
import os
import subprocess
from model.model import PredictGrowthLevel
from storage.utils import StorageHandler
from storage.schemas import CountryFeatures
from scraper_src.settings.logger import custom_logger
from dotenv import load_dotenv

app = FastAPI()
load_dotenv()

logger = custom_logger("Main")

AWS_ACCESS_KEY_ID = os.getenv("aws_access_key_id")
AWS_SECRET_ACCESS_KEY = os.getenv("aws_secret_access_key")
AWS_SESSION_TOKEN = os.getenv("aws_session_token")
AWS_REGION = os.getenv("aws_region")
BUCKET_NAME = os.getenv("bucket_name") 
PREFIX = "data/scraped_data/"

s3 = boto3.client(
    "s3",
    region_name=AWS_REGION,
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    aws_session_token=AWS_SESSION_TOKEN,
)

@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/docs")

@app.get("/run_scraper")
def run_scraper():
    result = subprocess.run(
        ["python", "-m", "scripts.run_scraper"],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": "."}
    )
    
    return {
        "return_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr
    }

@app.get("/download_country")
def download_country():
    path = StorageHandler.download_latest_country_csv()
    return {"message": f"Archivo descargado en {path}"}

@app.get("/download_images")
def download_images():
    image_dir = StorageHandler.download_all_images()
    return {"message": f"Imágenes descargadas en {image_dir}"}

@app.post("/predict")
def predict_growth_level(features: CountryFeatures):
    model = PredictGrowthLevel()
    prediction = model.predict(features.dict())
    return prediction

@app.get("/train")
def train_model(n_estimators= Query(default=4), criterion= Query(default="gini"), max_depth= Query(default=2)):
    model = PredictGrowthLevel()
    max_depth=int(max_depth)
    result = model.train(n_estimators=n_estimators, criterion=criterion, max_depth=max_depth)
    return result


