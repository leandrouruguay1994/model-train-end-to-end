import requests
import pandas as pd
from model.model import PredictGrowthLevel

#uvicorn main:app --reload
#python -m visualizer.gradio_app
API_URL = "http://127.0.0.1:8000/predict"

def predict_growth_level(total_population, density, annual_growth, porcentage_growth, birth_per_day, death_per_day, emigrations_per_day, net_change_per_day, population_change_2025):
    payload = {
        "total_population": total_population,
        "density": density,
        "annual_growth": annual_growth,
        "porcentage_growth": porcentage_growth,
        "birth_per_day": birth_per_day,
        "death_per_day": death_per_day,
        "emigrations_per_day": emigrations_per_day,
        "net_change_per_day": net_change_per_day,
        "population_change_2025": population_change_2025,
    }

    try:
        response = requests.post(API_URL, json=payload)
        if response.status_code == 200:
            result = response.json()
            return f"📊 Predicción: {result['prediction']}\n\n📈 Probabilidades:\n" + "\n".join(
                f"  - {k}: {v:.2f}" for k, v in result["probabilities"].items()
            )
        else:
            return f"❌ Error: {response.status_code}\n{response.text}"
    except Exception as e:
        return f"❌ Exception: {str(e)}"
    

