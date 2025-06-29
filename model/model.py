import boto3
import pandas as pd
import json
import joblib
from datetime import datetime
from io import BytesIO
from sklearn.ensemble import RandomForestClassifier
import os

class PredictGrowthLevel():
    def __init__(self):
        self.bucket = os.getenv("bucket_name")
        self.prefix = "data/scraped_data/"
        self.aws_region = os.getenv("aws_region")

        self.s3 = boto3.client(
            "s3",
            region_name=self.aws_region,
            aws_access_key_id=os.getenv("aws_access_key_id"),
            aws_secret_access_key=os.getenv("aws_secret_access_key"),
            aws_session_token=os.getenv("aws_session_token"),
        )

    def train(self, n_estimators=4, criterion="gini", max_depth=2):
        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=self.prefix)
        csv_files = [
            obj["Key"]
            for obj in response.get("Contents", [])
            if obj["Key"].endswith(".csv") and "countries_" in obj["Key"]
        ]

        if not csv_files:
            return {"error": "No se encontraron archivos .csv"}

        csv_files.sort(reverse=True)
        latest_csv_key = csv_files[0]

        response = self.s3.get_object(Bucket=self.bucket, Key=latest_csv_key)
        csv_content = response["Body"].read()
        df = pd.read_csv(BytesIO(csv_content))

        X = df[
            [
                "total_population",
                "density",
                "annual_growth",
                "porcentage_growth",
                "birth_per_day",
                "death_per_day",
                "emigrations_per_day",
                "net_change_per_day",
                "population_change_2025"
            ]
        ]
        y = df["growth_level"]

        model = RandomForestClassifier(n_estimators=n_estimators, criterion=criterion, max_depth=max_depth)
        model.fit(X, y)

        buffer = BytesIO()
        joblib.dump(model, buffer)
        buffer.seek(0)

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        model_key = f"{self.prefix}models/random_forest_model_{timestamp}.joblib"

        metadata = {
            "timestamp": timestamp,
            "modelo_s3_key": model_key,
            "csv_usado": latest_csv_key,
            "hiperparametros": {
                "n_estimators": n_estimators,
                "criterion": criterion,
                "max_depth": max_depth
            },
            "clases": list(model.classes_),
            "columnas_entrada": list(X.columns),
            "cantidad_datos": len(df)
        }
        # Saving model's metadata
        self.s3.put_object(Bucket=self.bucket, Key=f"{self.prefix}models/metadata_{timestamp}.json", Body=json.dumps(metadata), ContentType="application/json")

        # Saving model
        self.s3.put_object(Bucket=self.bucket, Key=model_key, Body=buffer.getvalue())

        return {
            "message": "Modelo entrenado y guardado correctamente",
            "archivo_usado": latest_csv_key,
            "modelo_guardado_en": model_key,
            "clases": list(model.classes_)
        }
    
    def predict(self, features: dict):

        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=f"{self.prefix}models/")
        model_files = [
            obj["Key"] for obj in response.get("Contents", [])
            if obj["Key"].endswith(".joblib") and "random_forest_model" in obj["Key"]
        ]
        if not model_files:
            return {"error": "No se encontraron modelos entrenados."}

        model_files.sort(reverse=True)
        latest_model_key = model_files[0]

        model_obj = self.s3.get_object(Bucket=self.bucket, Key=latest_model_key)
        model = joblib.load(BytesIO(model_obj["Body"].read()))

        input_df = pd.DataFrame([features])

        prediction = model.predict(input_df)[0]
        probabilities = model.predict_proba(input_df)[0]

        return {
            "prediction": prediction,
            "probabilities": dict(zip(model.classes_, map(float, probabilities))),
            "modelo_usado": latest_model_key
        }



