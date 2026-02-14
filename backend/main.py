from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import uuid
import aiofiles

from config import config
from models import ProcessingResult
from gemini_processor import get_processor, reset_processor, set_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    print("\n" + "="*50)
    print("🎙️  Hinglish Audio Processor Starting...")
    print("="*50)
    
    validation = config.validate()
    
    if not validation["valid"]:
        print("❌ Configuration Errors:")
        for error in validation["errors"]:
            print(f"   - {error}")
    else:
        print(f"✅ Service account: {config.GOOGLE_APPLICATION_CREDENTIALS}")
        print(f"✅ Project: {config.GOOGLE_CLOUD_PROJECT}")
        print(f"✅ Location: {config.GOOGLE_CLOUD_LOCATION}")
        print(f"✅ Model: {config.GEMINI_MODEL}")
    
    config.get_upload_path()
    print(f"✅ Upload directory: {config.UPLOAD_DIR}")
    print("="*50 + "\n")
    
    yield
    
    print("\n🛑 Shutting down...")
    reset_processor()
    
    try:
        for file in os.listdir(config.UPLOAD_DIR):
            os.remove(os.path.join(config.UPLOAD_DIR, file))
    except:
        pass


app = FastAPI(
    title="Hinglish Audio Processor",
    description="Convert Hinglish audio to transcripts with localization and emotion detection",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    validation = config.validate()
    return {
        "status": "running",
        "service": "Hinglish Audio Processor",
        "version": "1.0.0",
        "configured": validation["valid"],
        "project": config.GOOGLE_CLOUD_PROJECT if validation["valid"] else None
    }


@app.get("/health")
async def health_check():
    validation = config.validate()
    return {
        "status": "healthy" if validation["valid"] else "degraded",
        "components": {
            "api": "operational",
            "vertex_ai": "configured" if validation["valid"] else "not_configured",
            "project": config.GOOGLE_CLOUD_PROJECT,
            "location": config.GOOGLE_CLOUD_LOCATION,
            "model": config.GEMINI_MODEL
        },
        "errors": validation["errors"] if not validation["valid"] else []
    }


@app.get("/models")
async def list_models():
    """List available Gemini models"""
    return {
        "models": [
            {"id": "gemini-2.0-flash-001", "name": "Gemini 2.0 Flash", "description": "Latest, fastest"},
            {"id": "gemini-1.5-flash-001", "name": "Gemini 1.5 Flash", "description": "Fast, efficient"},
            {"id": "gemini-1.5-pro-001", "name": "Gemini 1.5 Pro", "description": "Most capable"},
        ],
        "current": config.GEMINI_MODEL
    }


@app.post("/process-audio", response_model=ProcessingResult)
async def process_audio(
    file: UploadFile = File(...),
    model: str = Query(default=None, description="Model to use for processing")
):
    """
    Process uploaded Hinglish audio file using Gemini via Vertex AI.
    
    Optionally specify a model via query parameter.
    """
    
    validation = config.validate()
    if not validation["valid"]:
        raise HTTPException(
            status_code=503,
            detail=f"Service not configured: {', '.join(validation['errors'])}"
        )
    
    # Update model if specified
    if model:
        print(f"[API] Using model: {model}")
        set_model(model)
    
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{file_ext}'. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}"
        )
    
    contents = await file.read()
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    
    file_size_mb = len(contents) / (1024 * 1024)
    if file_size_mb > config.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({file_size_mb:.1f}MB). Maximum: {config.MAX_FILE_SIZE_MB}MB"
        )
    
    print(f"\n📁 Received file: {file.filename}")
    print(f"   Content type: {file.content_type}")
    print(f"   Size: {file_size_mb:.2f} MB")
    print(f"   Model: {model or config.GEMINI_MODEL}")
    
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(config.UPLOAD_DIR, unique_filename)
    
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(contents)
    
    print(f"   Saved to: {file_path}")
    
    try:
        processor = get_processor()
        result = await processor.process_audio_complete(file_path, file.filename)
        return result
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Processing error: {error_msg}")
        
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            raise HTTPException(status_code=429, detail="API rate limit exceeded. Please wait and try again.")
        elif "403" in error_msg or "PERMISSION_DENIED" in error_msg:
            raise HTTPException(status_code=403, detail="Permission denied. Check service account permissions.")
        elif "404" in error_msg or "NOT_FOUND" in error_msg:
            raise HTTPException(status_code=404, detail="Model or resource not found.")
        else:
            raise HTTPException(status_code=500, detail=f"Processing failed: {error_msg}")
    
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"   Cleaned up: {file_path}")


@app.get("/supported-formats")
async def get_supported_formats():
    validation = config.validate()
    return {
        "formats": list(config.ALLOWED_EXTENSIONS),
        "max_file_size_mb": config.MAX_FILE_SIZE_MB,
        "max_duration_minutes": config.MAX_AUDIO_DURATION_MINUTES,
        "model": config.GEMINI_MODEL,
        "configured": validation["valid"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)