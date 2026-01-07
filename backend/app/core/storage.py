import io
from minio import Minio
from minio.error import S3Error
from app.core.config import settings

import os
import shutil

class StorageClient:
    def __init__(self):
        if settings.USE_LOCAL_STORAGE:
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            self.mode = "local"
        else:
            self.mode = "minio"
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
            self._ensure_bucket()

    def _ensure_bucket(self):
        if self.mode == "minio" and not self.client.bucket_exists(settings.MINIO_BUCKET_NAME):
            self.client.make_bucket(settings.MINIO_BUCKET_NAME)

    def upload_file(self, file_data: bytes, filename: str, content_type: str) -> str:
        if self.mode == "local":
            path = os.path.join(settings.UPLOAD_DIR, filename)
            with open(path, "wb") as f:
                f.write(file_data)
            return filename
        else:
            try:
                self.client.put_object(
                    settings.MINIO_BUCKET_NAME,
                    filename,
                    io.BytesIO(file_data),
                    length=len(file_data),
                    content_type=content_type,
                )
                return filename
            except S3Error as e:
                print("MinIO Error: ", e)
                raise e

    def get_object(self, filename: str):
        if self.mode == "local":
            path = os.path.join(settings.UPLOAD_DIR, filename)
            if os.path.exists(path):
                return open(path, "rb") # Helper should handle closing or return bytes generator?
                # StreamingResponse takes a file-like object. open() works.
                # But we should ensure it's closed? FastAPI handles it if we background task close?
                # Safest: Read bytes if small, or return open file handle (FastAPI StreamingResponse supports it)
            return None
        else:
            try:
                return self.client.get_object(settings.MINIO_BUCKET_NAME, filename)
            except S3Error as e:
                print("MinIO Get Error: ", e)
                return None

storage = StorageClient()
