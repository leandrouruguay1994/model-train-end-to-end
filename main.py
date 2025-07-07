from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from model.model import PredictGrowthLevel
from storage.utils import StorageHandler
from storage.schemas import CountryFeatures
from scraper_src.settings.logger import custom_logger
from dotenv import load_dotenv
from fastapi import UploadFile, File
import boto3
import os
import subprocess
import pandas as pd
import io

app = FastAPI(title="API Crecimiento poblacional", description="Predice niveles de crecimiento poblacional")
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

@app.get("/run_scraper", summary="Ejecutar scraper", description="El scraper extrae la información poblacional para cada país disponible en worldpopulationreview.com")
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

@app.post("/predict", summary="Predicción individual", description="Realiza la predicción del crecimiento poblacional en base a caracteristicas pre definidas")
def predict_growth_level(features: CountryFeatures):
    model = PredictGrowthLevel()
    prediction = model.predict(features.dict())
    return prediction

@app.post("/predict_batch", summary="Predicción en lotes", description="Realiza predicción en lotes al cargar un archivo csv")
def predict_batch(file: UploadFile = File(...)):
    model = PredictGrowthLevel()
    df = pd.read_csv(io.BytesIO(file.file.read()))
    df_result = model.predict_growth_level_batch(df)
    
    # En caso de error, devolver mensaje
    if isinstance(df_result, dict) and "error" in df_result:
        return {"error": df_result["error"]}
    if isinstance(df_result, str): 
        return {"error": df_result}
    
    return df_result.to_dict(orient="records")

@app.get("/train", summary="Entrenamiento de modelo", description="Entrena con los últimos datos disponibles y salva el mejor modelo encontrado")
def train_model():
    model = PredictGrowthLevel()
    result = model.train()
    return result


