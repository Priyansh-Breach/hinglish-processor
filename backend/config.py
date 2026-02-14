import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # Authentication - Service Account JSON file path
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv(
        "GOOGLE_APPLICATION_CREDENTIALS", 
        "./service-account.json"
    )
    
    # Vertex AI Configuration
    GOOGLE_CLOUD_PROJECT: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    GOOGLE_CLOUD_LOCATION: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    
    # Google Cloud Storage bucket for audio files
    # Will be auto-created if it doesn't exist
    GCS_BUCKET_NAME: str = os.getenv(
        "GCS_BUCKET_NAME", 
        ""  # Will be auto-generated if empty
    )
    
    # Model Configuration
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-001")
    
    # File handling
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    MAX_FILE_SIZE_MB: int = 25
    ALLOWED_EXTENSIONS: set = {".mp3", ".wav", ".m4a", ".ogg", ".webm", ".flac"}
    
    # MIME type mapping
    MIME_TYPES: dict = {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".m4a": "audio/mp4",
        ".ogg": "audio/ogg",
        ".webm": "audio/webm",
        ".flac": "audio/flac"
    }
    
    # Processing
    MAX_AUDIO_DURATION_MINUTES: int = 10
    
    # Rate limiting / Retry
    MAX_RETRIES: int = 3
    RETRY_DELAY_SECONDS: int = 5
    
    @classmethod
    def get_bucket_name(cls) -> str:
        """Get or generate bucket name"""
        if cls.GCS_BUCKET_NAME:
            return cls.GCS_BUCKET_NAME
        
        # Auto-generate bucket name from project ID
        if cls.GOOGLE_CLOUD_PROJECT:
            cls.GCS_BUCKET_NAME = f"hinglish-audio-{cls.GOOGLE_CLOUD_PROJECT}"
            return cls.GCS_BUCKET_NAME
        
        raise ValueError("Cannot generate bucket name without GOOGLE_CLOUD_PROJECT")
    
    @classmethod
    def validate(cls) -> dict:
        """Check configuration and return status"""
        status = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check for service account file
        if not os.path.exists(cls.GOOGLE_APPLICATION_CREDENTIALS):
            status["valid"] = False
            status["errors"].append(
                f"Service account file not found: {cls.GOOGLE_APPLICATION_CREDENTIALS}"
            )
        
        # Check for project ID
        if not cls.GOOGLE_CLOUD_PROJECT:
            status["valid"] = False
            status["errors"].append("GOOGLE_CLOUD_PROJECT not set")
        
        # Set bucket name if not provided
        if not cls.GCS_BUCKET_NAME and cls.GOOGLE_CLOUD_PROJECT:
            cls.GCS_BUCKET_NAME = f"hinglish-audio-{cls.GOOGLE_CLOUD_PROJECT}"
            status["warnings"].append(f"Auto-generated bucket name: {cls.GCS_BUCKET_NAME}")
        
        return status
    
    @classmethod
    def get_upload_path(cls) -> str:
        """Ensure upload directory exists and return path"""
        os.makedirs(cls.UPLOAD_DIR, exist_ok=True)
        return cls.UPLOAD_DIR
    
    @classmethod
    def get_mime_type(cls, file_ext: str) -> str:
        """Get MIME type for file extension"""
        return cls.MIME_TYPES.get(file_ext.lower(), "audio/mpeg")


# Create config instance
config = Config()