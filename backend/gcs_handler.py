"""
Google Cloud Storage handler for audio file uploads.
With retry logic for network errors.
"""

import os
import uuid
import time
from google.cloud import storage
from google.cloud.exceptions import NotFound, Conflict
from google.oauth2 import service_account
from requests.exceptions import RequestException, SSLError, ConnectionError

from config import config


class GCSHandler:
    """Handles uploading and deleting files from Google Cloud Storage"""
    
    MAX_UPLOAD_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    def __init__(self):
        """Initialize GCS client with service account credentials"""
        
        print(f"[GCS] Initializing...")
        
        # Load credentials
        credentials = service_account.Credentials.from_service_account_file(
            config.GOOGLE_APPLICATION_CREDENTIALS
        )
        
        # Initialize client
        self.client = storage.Client(
            project=config.GOOGLE_CLOUD_PROJECT,
            credentials=credentials
        )
        
        self.bucket_name = config.GCS_BUCKET_NAME
        
        # Ensure bucket exists
        self.bucket = self._ensure_bucket_exists()
        
        print(f"[GCS] ✓ Ready with bucket: {self.bucket_name}")
    
    def _ensure_bucket_exists(self):
        """Check if bucket exists, create if it doesn't"""
        try:
            bucket = self.client.get_bucket(self.bucket_name)
            print(f"[GCS] Found existing bucket: {self.bucket_name}")
            return bucket
        except NotFound:
            print(f"[GCS] Bucket '{self.bucket_name}' not found. Creating...")
            return self._create_bucket()
        except Exception as e:
            print(f"[GCS] Error checking bucket: {e}")
            raise
    
    def _create_bucket(self):
        """Create a new GCS bucket"""
        try:
            bucket = self.client.bucket(self.bucket_name)
            bucket.storage_class = "STANDARD"
            
            new_bucket = self.client.create_bucket(
                bucket,
                location=config.GOOGLE_CLOUD_LOCATION,
                project=config.GOOGLE_CLOUD_PROJECT
            )
            
            print(f"[GCS] ✓ Created bucket: {self.bucket_name} in {config.GOOGLE_CLOUD_LOCATION}")
            
            # Set lifecycle rule
            new_bucket.lifecycle_rules = [{
                "action": {"type": "Delete"},
                "condition": {"age": 1}
            }]
            new_bucket.patch()
            print(f"[GCS] ✓ Set auto-cleanup lifecycle rule (1 day)")
            
            return new_bucket
            
        except Conflict:
            print(f"[GCS] Bucket was just created, fetching...")
            return self.client.get_bucket(self.bucket_name)
        except Exception as e:
            print(f"[GCS] ❌ Failed to create bucket: {e}")
            raise
    
    def upload_audio(self, local_path: str, original_filename: str) -> tuple[str, str]:
        """
        Upload audio file to GCS with retry logic.
        """
        file_ext = os.path.splitext(original_filename)[1].lower()
        blob_name = f"hinglish-audio/{uuid.uuid4()}{file_ext}"
        
        print(f"[GCS] Uploading to gs://{self.bucket_name}/{blob_name}")
        
        last_error = None
        
        for attempt in range(self.MAX_UPLOAD_RETRIES):
            try:
                blob = self.bucket.blob(blob_name)
                content_type = config.get_mime_type(file_ext)
                
                # Use resumable upload for better reliability
                blob.upload_from_filename(
                    local_path, 
                    content_type=content_type,
                    timeout=120  # 2 minute timeout
                )
                
                gcs_uri = f"gs://{self.bucket_name}/{blob_name}"
                print(f"[GCS] ✓ Uploaded: {gcs_uri}")
                return gcs_uri, blob_name
                
            except (SSLError, ConnectionError, RequestException) as e:
                last_error = e
                print(f"[GCS] ⚠️ Network error on attempt {attempt + 1}/{self.MAX_UPLOAD_RETRIES}: {e}")
                
                if attempt < self.MAX_UPLOAD_RETRIES - 1:
                    wait_time = self.RETRY_DELAY * (attempt + 1)
                    print(f"[GCS] Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    
                    # Refresh bucket connection
                    try:
                        self.bucket = self.client.get_bucket(self.bucket_name)
                    except:
                        pass
            
            except Exception as e:
                # Non-network error, don't retry
                print(f"[GCS] ❌ Upload failed: {e}")
                raise
        
        raise Exception(f"Failed to upload after {self.MAX_UPLOAD_RETRIES} attempts: {last_error}")
    
    def delete_audio(self, blob_name: str) -> bool:
        """Delete audio file from GCS."""
        try:
            blob = self.bucket.blob(blob_name)
            blob.delete()
            print(f"[GCS] ✓ Deleted: {blob_name}")
            return True
        except NotFound:
            print(f"[GCS] File already deleted: {blob_name}")
            return True
        except Exception as e:
            print(f"[GCS] Warning: Could not delete {blob_name}: {e}")
            return False


# Singleton
_gcs_handler = None


def get_gcs_handler() -> GCSHandler:
    global _gcs_handler
    if _gcs_handler is None:
        _gcs_handler = GCSHandler()
    return _gcs_handler


def reset_gcs_handler():
    global _gcs_handler
    _gcs_handler = None