from typing import BinaryIO
from minio import Minio
from minio.error import S3Error
from src.config import minio_config


class StorageService:
    def __init__(self):
        self.client = Minio(
            endpoint=minio_config.endpoint,
            access_key=minio_config.access_key,
            secret_key=minio_config.secret_key,
            secure=minio_config.secure,
        )
        self.bucket_name = minio_config.bucket_name
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self) -> None:
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
        except Exception as e:
            raise RuntimeError(f"Failed to connect to MinIO or create bucket: {e}")

    def upload_file(
        self,
        *,
        object_name: str,
        data: BinaryIO,
        length: int,
        content_type: str = "application/octet-stream",
    ) -> str:
        """
        Uploads a file-like object to MinIO bucket.
        Returns the object name.
        """
        try:
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=data,
                length=length,
                content_type=content_type,
            )
            return object_name
        except S3Error as e:
            raise RuntimeError(f"MinIO storage error during upload: {e}")
        except Exception as e:
            raise RuntimeError(f"Unexpected error during upload to MinIO: {e}")

    def download_file(self, *, object_name: str, local_path: str) -> None:
        """
        Downloads a file from MinIO bucket to a local file path.
        """
        try:
            self.client.fget_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                file_path=local_path,
            )
        except S3Error as e:
            raise RuntimeError(f"MinIO storage error during download: {e}")
        except Exception as e:
            raise RuntimeError(f"Unexpected error during download from MinIO: {e}")

    def delete_file(self, *, object_name: str) -> None:
        """
        Deletes a file from MinIO bucket.
        """
        try:
            self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
        except S3Error as e:
            raise RuntimeError(f"MinIO storage error during deletion: {e}")
        except Exception as e:
            raise RuntimeError(f"Unexpected error during deletion from MinIO: {e}")
