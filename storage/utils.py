from pathlib import Path
from datetime import datetime
import boto3
import os
import io
import logging
from dotenv import load_dotenv

load_dotenv()

class StorageHandler:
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

    def download_latest_csv(self, local_dir: str = "data/downloads") -> str:

        os.makedirs(local_dir, exist_ok=True)

        response = self.s3.list_objects_v2(Bucket=self.bucket, Prefix=self.prefix)
        csv_files = [
            obj["Key"]
            for obj in response.get("Contents", [])
            if obj["Key"].endswith(".csv") and "countries_" in obj["Key"]
        ]

        if not csv_files:
            raise FileNotFoundError("No se encontraron archivos CSV.")

        # Obtener el archivo más reciente
        csv_files.sort(reverse=True)
        latest_key = csv_files[0]

        response = self.s3.get_object(Bucket=self.bucket, Key=latest_key)
        content = response["Body"].read()

        local_path = os.path.join(local_dir, Path(latest_key).name)
        with open(local_path, "wb") as f:
            f.write(content)

        return local_path

    def download_images_folder(self, local_dir: str = "data/images") -> None:

        os.makedirs(local_dir, exist_ok=True)

        prefix = f"{self.prefix}images/"
        paginator = self.s3.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self.bucket, Prefix=prefix)

        for page in pages:
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.endswith("/"):
                    continue  

                local_path = os.path.join(local_dir, os.path.relpath(key, prefix))
                os.makedirs(os.path.dirname(local_path), exist_ok=True)

                self.s3.download_file(self.bucket, key, local_path)

class S3LogHandler(logging.Handler):
    def __init__(self, bucket_name, key_prefix="logging/", log_filename=None):
        super().__init__()
        self.s3 = boto3.client("s3")
        self.bucket_name = bucket_name
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        self.log_key = f"{key_prefix}{log_filename or f'log_{timestamp}.log'}"
        self._buffer = io.StringIO()

    def emit(self, record):
        log_entry = self.format(record)
        self._buffer.write(log_entry + "\n")
        self.flush()

    def flush(self):
        self._buffer.seek(0)
        try:
            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=self.log_key,
                Body=self._buffer.getvalue().encode("utf-8")
            )
        except Exception as e:
            print(f"Error subiendo log a S3: {e}")
        self._buffer = io.StringIO()