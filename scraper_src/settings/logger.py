from datetime import datetime
from logging import Logger, Formatter, StreamHandler, Handler, DEBUG, getLogger
from storage.utils import S3LogHandler
from dotenv import load_dotenv
import os
import boto3
import io

load_dotenv()

def custom_logger(logger_name: str) -> Logger:
    """
    Crea un logger que imprime en consola y sube logs a S3.
    """
    bucket_name = os.getenv("bucket_name")

    logger = getLogger(logger_name)
    logger.setLevel(DEBUG)

    if not logger.hasHandlers():
        # Handler de consola
        console_handler = StreamHandler()
        console_handler.setLevel(DEBUG)
        formatter = Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        # Handler de S3
        s3_handler = S3LogHandler(bucket_name=bucket_name, key_prefix="logging/", log_filename=f"scrapper_{timestamp}")
        s3_handler.setLevel(DEBUG)
        s3_handler.setFormatter(formatter)
        logger.addHandler(s3_handler)

    logger.propagate = False
    return logger