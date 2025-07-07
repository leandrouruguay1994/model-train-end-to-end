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

        # Features selection
        X = df[
            [
                "total_population", "density", "annual_growth", "porcentage_growth",
                "birth_per_day", "death_per_day", "emigrations_per_day",
                "net_change_per_day", "population_change_2025"
            ]
        ]
        y = df["growth_level"]

        le = LabelEncoder()
        y = le.fit_transform(y)

        feature_names = X.columns
        scaler = StandardScaler()
        X = scaler.fit_transform(X)

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

        lasso = Lasso(alpha=0.01)
        lasso.fit(X_train, y_train)

        selector = SelectFromModel(lasso, prefit=True)
        X_train = selector.transform(X_train)
        X_test = selector.transform(X_test)
        selected_columns = feature_names[selector.get_support()]

        param_grid = {
            "n_estimators": [4, 6],
            "max_depth": [2, 5],
            "criterion": ["gini", "entropy"]
        }

        grid_search = GridSearchCV(RandomForestClassifier(), param_grid, cv=3, scoring='f1_weighted')
        grid_search.fit(X_train, y_train)

        best_model = grid_search.best_estimator_
        best_params = grid_search.best_params_

        y_pred = best_model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted')

        # Guardar modelo
        buffer = BytesIO()
        joblib.dump(best_model, buffer)
        buffer.seek(0)

        model_key = f"{self.prefix}models/model_{timestamp}/random_forest_model_{timestamp}.joblib"

        preproc_buffer = BytesIO()
        joblib.dump({"scaler": scaler, "label_encoder": le, "feature_selector": selector}, preproc_buffer)
        preproc_buffer.seek(0)

        self.s3.put_object(
            Bucket=self.bucket,
            Key=f"{self.prefix}models/model_{timestamp}/preprocessors_{timestamp}.joblib",
            Body=preproc_buffer.getvalue()
        )

        # Guardar metadatos
        metadata = {
            "timestamp": timestamp,
            "modelo_s3_key": model_key,
            "csv_usado": latest_csv_key,
            "accuracy_test": accuracy,
            "f1_score_test": f1,
            "columnas_seleccionadas": list(selected_columns),
            "hiperparametros": best_params,
            "clases": list(best_model.classes_),
            "columnas_entrada": list(feature_names),
            "cantidad_datos_total": len(df),
            "train_size": len(X_train),
            "test_size": len(X_test)
        }

        self.s3.put_object(
            Bucket=self.bucket,
            Key=f"{self.prefix}models/model_{timestamp}/metadata_{timestamp}.json",
            Body=json.dumps(metadata, default=str),
            ContentType="application/json"
        )
        self.s3.put_object(
            Bucket=self.bucket,
            Key=model_key,
            Body=buffer.getvalue()
        )

        return {
            "message": "Modelo entrenado y guardado correctamente con GridSearchCV",
            "mejores_hiperparametros": {k: (int(v) if isinstance(v, (np.integer, int)) else float(v) if isinstance(v, (np.floating, float)) else str(v)) for k, v in best_params.items()},
            "archivo_usado": latest_csv_key,
            "modelo_guardado_en": model_key,
            "accuracy_test": float(accuracy),
            "f1_score_test": float(f1)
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

    def predict_growth_level_batch(self, df):
        try:
            # Buscar el modelo más reciente
            response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=f"{self.prefix}models/")
            model_files = [
                obj["Key"] for obj in response.get("Contents", [])
                if obj["Key"].endswith(".joblib") and "random_forest_model" in obj["Key"]
            ]
            if not model_files:
                return {"error": "No se encontraron modelos entrenados."}

            model_files.sort(reverse=True)
            latest_model_key = model_files[0]

            # Descargar y cargar el modelo una vez
            model_obj = self.s3.get_object(Bucket=self.bucket, Key=latest_model_key)
            model = joblib.load(BytesIO(model_obj["Body"].read()))

            # Preprocesar el DataFrame
            required_columns = [
                "Total Population", "Density", "Annual Growth", "Porcentage Growth",
                "Births per Day", "Deaths per Day", "Emigrations per Day",
                "Net Change per Day", "Population Change 2025"
            ]
            for col in required_columns:
                if col not in df.columns:
                    return {"error": f"Falta la columna requerida: {col}"}

            features_df = df[required_columns].copy()
            features_df.columns = [
                "total_population", "density", "annual_growth", "porcentage_growth",
                "birth_per_day", "death_per_day", "emigrations_per_day",
                "net_change_per_day", "population_change_2025"
            ]

            # Predecir
            predictions = model.predict(features_df)
            probabilities = model.predict_proba(features_df)

            df["prediction"] = predictions
            for i, label in enumerate(model.classes_):
                df[f"prob_{label}"] = probabilities[:, i]

            df["modelo_usado"] = latest_model_key

            return df

        except Exception as e:
            import logging
            logging.exception("Error en predicción por lotes")
            return f"Error: {e}"


