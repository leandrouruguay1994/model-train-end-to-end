import requests
import pandas as pd
from model.model import PredictGrowthLevel

#uvicorn main:app --reload
#python -m visualizer.gradio_app
API_URL = "http://3.235.137.100:8000/predict"

def predict_growth_level(total_population, density, annual_growth, birth_per_day, death_per_day,
                         emigrations_per_day, net_change_per_day, population_change_2025):
    payload = {
        "total_population": total_population,
        "density": density,
        "annual_growth": annual_growth,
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
            if 'prediction_label' in result and 'probabilities' in result:
                return f"📊 Predicción: {result['prediction_label']}\n\n📈 Probabilidades:\n" + "\n".join(
                    f"  - {k}: {v:.2f}" for k, v in result["probabilities"].items()
                )
            elif 'error' in result:
                return f"❌ Error desde API: {result['error']}"
            else:
                return f"❌ Respuesta inesperada: {result}"
        else:
            return f"❌ Error: {response.status_code}\n{response.text}"
    except Exception as e:
        return f"❌ Exception: {str(e)}"
    
def predict_growth_level_batch(df: pd.DataFrame) -> pd.DataFrame:
    try:
        predictor = PredictGrowthLevel()
        results = []

        for _, row in df.iterrows():
            features = {
                "total_population": row["total_population"],
                "density": row["density"],
                "annual_growth": row["annual_growth"],
                "birth_per_day": row["birth_per_day"],
                "death_per_day": row["death_per_day"],
                "emigrations_per_day": row["emigrations_per_day"],
                "net_change_per_day": row["net_change_per_day"],
                "population_change_2025": row["population_change_2025"],
            }
            result = predictor.predict(features)
            results.append(result)

        # Armar columnas a agregar
        df["prediction"] = [r.get("prediction") for r in results]
        df["modelo_usado"] = [r.get("modelo_usado") for r in results]

        # Extraer probabilidades si están disponibles
        if results and isinstance(results[0].get("probabilities"), dict):
            for class_name in results[0]["probabilities"].keys():
                df[f"prob_{class_name}"] = [r["probabilities"].get(class_name, 0.0) for r in results]

        return df

    except Exception as e:
        import logging
        logging.exception("Error en predicción por lotes")
        return pd.DataFrame({"error": [str(e)]})

