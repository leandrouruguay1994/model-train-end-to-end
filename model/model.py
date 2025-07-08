from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import Lasso
from sklearn.feature_selection import SelectFromModel
from fastapi.encoders import jsonable_encoder
from storage.utils import S3LogHandler
from datetime import datetime
from io import BytesIO
from dotenv import load_dotenv
import pandas as pd
import numpy as np
import boto3
import json
import joblib
import logging
import re
import os

load_dotenv()

#Logging configurations
bucket_name = os.getenv("bucket_name")

formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()
logger.setLevel(logging.INFO)

timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

s3_handler = S3LogHandler(
    bucket_name=bucket_name,
    key_prefix="logging/",
    log_filename=f"model_{timestamp}"
)
s3_handler.setLevel(logging.INFO)
s3_handler.setFormatter(formatter)
logger.addHandler(s3_handler)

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

    def train(self):
        # Leer datos desde S3
        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=self.prefix)
        csv_files = [
            obj["Key"] for obj in response.get("Contents", [])
            if obj["Key"].endswith(".csv") and "countries_" in obj["Key"]
        ]
        if not csv_files:
            return {"error": "No se encontraron archivos .csv"}

        csv_files.sort(reverse=True)
        latest_csv_key = csv_files[0]

        response = self.s3.get_object(Bucket=self.bucket, Key=latest_csv_key)
        csv_content = response["Body"].read()
        df = pd.read_csv(BytesIO(csv_content))

        # Columnas a usar
        columnas_usadas = [
            "total_population", "density", "annual_growth",
            "birth_per_day", "death_per_day", "emigrations_per_day",
            "net_change_per_day", "population_change_2025"
        ]
        X = df[columnas_usadas]
        y = df["growth_level"]

        # Codificar etiquetas
        le = LabelEncoder()
        y_encoded = le.fit_transform(y)

        # Split
        X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2)

        # Escalar
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # GridSearch
        param_grid = {
            "n_estimators": [4, 6],
            "max_depth": [2, 5],
            "criterion": ["gini", "entropy"]
        }
        grid_search = GridSearchCV(RandomForestClassifier(), param_grid, cv=3, scoring='f1_weighted')
        grid_search.fit(X_train_scaled, y_train)

        best_model = grid_search.best_estimator_

        # Evaluación
        y_pred = best_model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average="weighted")

        # Guardar modelo
        buffer = BytesIO()
        joblib.dump(best_model, buffer)
        buffer.seek(0)

        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        model_key = f"{self.prefix}models/model_{timestamp}/random_forest_model_{timestamp}.joblib"

        # Guardar preprocesamiento
        preproc = {
            "scaler": scaler,
            "label_encoder": le,
            "used_columns": columnas_usadas
        }
        preproc_buffer = BytesIO()
        joblib.dump(preproc, preproc_buffer)
        preproc_buffer.seek(0)

        self.s3.put_object(
            Bucket=self.bucket,
            Key=f"{self.prefix}models/model_{timestamp}/preprocessors_{timestamp}.joblib",
            Body=preproc_buffer.getvalue()
        )
        self.s3.put_object(
            Bucket=self.bucket,
            Key=model_key,
            Body=buffer.getvalue()
        )

        # Guardar metadatos
        metadata = {
            "timestamp": timestamp,
            "modelo_s3_key": model_key,
            "csv_usado": latest_csv_key,
            "accuracy_test": float(accuracy),
            "f1_score_test": float(f1),
            "columnas_utilizadas": columnas_usadas,
            "hiperparametros": grid_search.best_params_,
            "clases": list(best_model.classes_)
        }
        self.s3.put_object(
            Bucket=self.bucket,
            Key=f"{self.prefix}models/model_{timestamp}/metadata_{timestamp}.json",
            Body=json.dumps(metadata, default=str),
            ContentType="application/json"
        )

        return {
            "message": "Modelo entrenado correctamente con GridSearch y 8 features",
            "modelo_guardado_en": model_key,
            "accuracy_test": float(accuracy),
            "f1_score_test": float(f1),
            "mejores_hiperparametros": grid_search.best_params_
        }

    def predict(self, features: dict):
        # Buscar todos los modelos disponibles
        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=f"{self.prefix}models/")
        model_paths = [
            obj["Key"] for obj in response.get("Contents", [])
            if "random_forest_model" in obj["Key"] and obj["Key"].endswith(".joblib")
        ]

        if not model_paths:
            return {"error": "No se encontraron modelos entrenados."}

        # Extraer timestamp y ordenar por el más reciente
        def extraer_timestamp(model_path):
            match = re.search(r"model_(\d{14})", model_path)  # YYYYMMDDHHMMSS → 14 dígitos
            return match.group(1) if match else ""

        model_paths.sort(key=lambda k: extraer_timestamp(k), reverse=True)
        latest_model_key = model_paths[0]
        
        # Obtener el folder base para buscar también el preproc
        base_folder = latest_model_key.rsplit("/", 1)[0]
        timestamp = extraer_timestamp(latest_model_key)
        preproc_key = f"{base_folder}/preprocessors_{timestamp}.joblib"

        # Cargar modelo
        model_obj = self.s3.get_object(Bucket=self.bucket, Key=latest_model_key)
        model = joblib.load(BytesIO(model_obj["Body"].read()))

        # Cargar preprocesadores
        preproc_obj = self.s3.get_object(Bucket=self.bucket, Key=preproc_key)
        preprocessors = joblib.load(BytesIO(preproc_obj["Body"].read()))

        scaler = preprocessors["scaler"]
        label_encoder = preprocessors["label_encoder"]
        used_columns = preprocessors["used_columns"]

        # Crear input como DataFrame
        input_df = pd.DataFrame([features])

        # Validar columnas requeridas
        missing = [col for col in used_columns if col not in input_df.columns]
        if missing:
            return {"error": f"Faltan columnas necesarias en el input: {missing}"}

        # Ordenar columnas
        input_df = input_df[used_columns]

        # Escalar
        input_scaled = scaler.transform(input_df)

        # Verificar consistencia
        if input_scaled.shape[1] != model.n_features_in_:
            return {"error": f"El modelo espera {model.n_features_in_} features, pero se recibieron {input_scaled.shape[1]}"}

        # Predecir
        prediction = model.predict(input_scaled)[0]
        prediction_label = label_encoder.inverse_transform([prediction])[0]
        probabilities = model.predict_proba(input_scaled)[0]
        classes = label_encoder.inverse_transform(model.classes_)

        return jsonable_encoder({
            "prediction": int(prediction),
            "prediction_label": prediction_label,
            "probabilities": dict(zip(map(str, classes), map(float, probabilities))),
            "modelo_usado": latest_model_key
        })

    def predict_growth_level_batch(self, df):
        # Buscar todos los modelos disponibles
        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=f"{self.prefix}models/")
        model_paths = [
            obj["Key"] for obj in response.get("Contents", [])
            if "random_forest_model" in obj["Key"] and obj["Key"].endswith(".joblib")
        ]

        if not model_paths:
            return {"error": "No se encontraron modelos entrenados."}

        # Extraer timestamp y ordenar por el más reciente
        def extraer_timestamp(model_path):
            match = re.search(r"model_(\d{14})", model_path)
            return match.group(1) if match else ""

        model_paths.sort(key=lambda k: extraer_timestamp(k), reverse=True)
        latest_model_key = model_paths[0]
        base_folder = latest_model_key.rsplit("/", 1)[0]
        timestamp = extraer_timestamp(latest_model_key)
        latest_preproc_key = f"{base_folder}/preprocessors_{timestamp}.joblib"

        # Cargar modelo
        model_obj = self.s3.get_object(Bucket=self.bucket, Key=latest_model_key)
        model = joblib.load(BytesIO(model_obj["Body"].read()))

        # Cargar preprocesadores
        preproc_obj = self.s3.get_object(Bucket=self.bucket, Key=latest_preproc_key)
        preproc = joblib.load(BytesIO(preproc_obj["Body"].read()))

        scaler = preproc["scaler"]
        label_encoder = preproc["label_encoder"]
        used_columns = preproc["used_columns"]

        # Verificar columnas necesarias
        missing = [col for col in used_columns if col not in df.columns]
        if missing:
            return {"error": f"Faltan columnas necesarias: {missing}"}

        # Filtrar y ordenar columnas
        features_df = df[used_columns].copy()
        X_scaled = scaler.transform(features_df)

        # Verificar consistencia
        if X_scaled.shape[1] != model.n_features_in_:
            return {"error": f"El modelo espera {model.n_features_in_} features, pero se recibieron {X_scaled.shape[1]}"}

        # Predecir
        predictions = model.predict(X_scaled)
        probabilities = model.predict_proba(X_scaled)

        # Agregar al DataFrame original
        df["prediction"] = predictions
        df["growth_level"] = label_encoder.inverse_transform(predictions)

        for i, label in enumerate(model.classes_):
            df[f"prob_{label}"] = probabilities[:, i]

        df["modelo_usado"] = latest_model_key

        # Opcional: texto legible
        etiqueta_numerica_a_texto = {
            0: "negative",
            1: "low",
            2: "medium",
            3: "high"
        }
        df["growth_level_mapped"] = df["prediction"].map(etiqueta_numerica_a_texto)

        return df

