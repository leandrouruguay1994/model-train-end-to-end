from visualizer.utils.visualizer import predict_growth_level, predict_growth_level_batch
from storage.utils import S3LogHandler
from datetime import datetime
from dotenv import load_dotenv
import gradio as gr
import os
import logging

load_dotenv()

# Logging configurations
bucket_name = os.getenv("bucket_name")

timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

# Crear el logger raíz
logger = logging.getLogger()
logger.setLevel(logging.INFO)

formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

s3_handler = S3LogHandler(
    bucket_name=bucket_name,
    key_prefix="logging/",
    log_filename=f"gradio_log_{timestamp}"
)
s3_handler.setLevel(logging.INFO)
s3_handler.setFormatter(formatter)
logger.addHandler(s3_handler)

# Inputs para predicción individual
inputs_individual = [
    gr.Number(label="Total Population"),
    gr.Number(label="Density"),
    gr.Number(label="Annual Growth"),
    gr.Number(label="Porcentage Growth"),
    gr.Number(label="Births per Day"),
    gr.Number(label="Deaths per Day"),
    gr.Number(label="Emigrations per Day"),
    gr.Number(label="Net Change per Day"),
    gr.Number(label="Population Change 2025"),
]

# Interfaz de predicción individual
individual_tab = gr.Interface(
    fn=predict_growth_level,
    inputs=inputs_individual,
    outputs="text",
    title="Predicción Individual",
    description="Predice el crecimiento poblacional de un país a partir de datos numéricos.",
    theme="shivi/calm_seafoam"
)

# Interfaz de predicción por lotes (batch)
batch_tab = gr.Interface(
    fn=predict_growth_level_batch,
    inputs=gr.Dataframe(headers=[
        "total_population", "density", "annual_growth", "porcentage_growth",
        "birth_per_day", "death_per_day", "emigrations_per_day",
        "net_change_per_day", "population_change_2025"
    ], label="Cargá el CSV con las columnas requeridas"),
    outputs="dataframe",
    title="Predicción por Lotes",
    description="Subí un conjunto de datos con varios países para predecir el crecimiento de cada uno.",
    theme="shivi/calm_seafoam"
)

# Tabs combinadas
demo = gr.TabbedInterface(
    interface_list=[individual_tab, batch_tab],
    tab_names=["Predicción Individual", "Predicción por Lotes"],
    theme="shivi/calm_seafoam"
)

# Ejecutar
demo.launch(debug=True)


