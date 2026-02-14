"""
Gemini API integration using Vertex AI with GCS for audio files.
"""

import json
import os
import re
import asyncio
import traceback
from typing import Optional

from google import genai
from google.genai import types
from google.oauth2 import service_account

from config import config
from gcs_handler import get_gcs_handler
from prompts import (
    SYSTEM_CONTEXT,
    get_transcript_prompt,
    get_emotion_prompt,
    get_localization_prompt,
    get_explanation_prompt
)
from models import (
    ProcessingResult,
    TranscriptSegment,
    LocalizedSegment,
    EmotionTag,
    ExplanationItem
)


class GeminiProcessor:
    """Handles all Gemini API interactions using Vertex AI"""
    
    def __init__(self):
        """Initialize the Gemini client with service account credentials"""
        
        validation = config.validate()
        if not validation["valid"]:
            raise ValueError(f"Configuration errors: {validation['errors']}")
        
        print(f"[Gemini] Loading credentials from: {config.GOOGLE_APPLICATION_CREDENTIALS}")
        
        credentials = service_account.Credentials.from_service_account_file(
            config.GOOGLE_APPLICATION_CREDENTIALS,
            scopes=['https://www.googleapis.com/auth/cloud-platform']
        )
        
        self.client = genai.Client(
            vertexai=True,
            project=config.GOOGLE_CLOUD_PROJECT,
            location=config.GOOGLE_CLOUD_LOCATION,
            credentials=credentials
        )
        
        self.model = config.GEMINI_MODEL
        self.gcs = get_gcs_handler()
        
        print(f"[Gemini] Initialized with project: {config.GOOGLE_CLOUD_PROJECT}")
        print(f"[Gemini] Location: {config.GOOGLE_CLOUD_LOCATION}")
        print(f"[Gemini] Model: {self.model}")
    
    def _extract_json(self, text: str, debug_label: str = "response") -> dict:
        """Extract JSON from Gemini response."""
        print(f"\n[JSON Parser] === Parsing {debug_label} ===")
        print(f"[JSON Parser] Raw length: {len(text)} chars")
        print(f"[JSON Parser] Full response:\n---START---\n{text}\n---END---\n")
        
        # Step 1: Extract from code blocks
        code_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text, re.IGNORECASE)
        if code_block_match:
            text = code_block_match.group(1).strip()
            print(f"[JSON Parser] Extracted from code block")
        
        # Step 2: Find JSON object if not starting with {
        if not text.strip().startswith('{'):
            json_match = re.search(r'(\{[\s\S]*\})', text)
            if json_match:
                text = json_match.group(1)
                print(f"[JSON Parser] Found JSON object in text")
            else:
                print(f"[JSON Parser] No JSON object found!")
                raise ValueError(f"No JSON found in {debug_label}")
        
        # Step 3: Clean up
        text = text.strip()
        text = re.sub(r',(\s*[}\]])', r'\1', text)  # Remove trailing commas
        
        # Step 4: Parse
        try:
            result = json.loads(text)
            print(f"[JSON Parser] ✓ Parsed successfully, keys: {list(result.keys())}")
            return result
        except json.JSONDecodeError as e:
            print(f"[JSON Parser] ❌ Parse error: {e}")
            print(f"[JSON Parser] Attempted to parse:\n{text[:500]}")
            raise ValueError(f"JSON parse error in {debug_label}: {e}")
    
    def _safe_parse(self, text: str, label: str, key: str) -> dict:
        """Safely parse with fallback."""
        try:
            result = self._extract_json(text, label)
            if key not in result:
                print(f"[JSON Parser] Key '{key}' not found, available: {list(result.keys())}")
                # Try to find any list
                for k, v in result.items():
                    if isinstance(v, list):
                        return {key: v}
                return {key: []}
            return result
        except Exception as e:
            print(f"[JSON Parser] Error in {label}: {e}")
            return {key: []}
    
    async def _call_with_retry(self, func, *args, **kwargs):
        """Call with retry for rate limits."""
        for attempt in range(config.MAX_RETRIES):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    wait = config.RETRY_DELAY_SECONDS * (attempt + 1)
                    print(f"[Gemini] Rate limited, waiting {wait}s...")
                    await asyncio.sleep(wait)
                else:
                    raise
        raise Exception("Max retries exceeded")
    
    async def transcribe_audio(self, audio_path: str, original_filename: str) -> tuple[list[TranscriptSegment], str]:
        """Transcribe audio."""
        print(f"[Gemini] Starting transcription: {audio_path}")
        
        gcs_uri, blob_name = self.gcs.upload_audio(audio_path, original_filename)
        file_ext = os.path.splitext(original_filename)[1].lower()
        mime_type = config.get_mime_type(file_ext)
        
        print(f"[Gemini] GCS URI: {gcs_uri}, MIME: {mime_type}")
        
        try:
            async def do_transcription():
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[
                                types.Part.from_uri(file_uri=gcs_uri, mime_type=mime_type),
                                types.Part.from_text(text=get_transcript_prompt())
                            ]
                        )
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_CONTEXT,
                        temperature=0.3,
                    )
                )
                return response.text
            
            response_text = await self._call_with_retry(do_transcription)
            result = self._safe_parse(response_text, "transcription", "segments")
            
            segments = [
                TranscriptSegment(
                    start_time=float(s.get("start_time", 0)),
                    end_time=float(s.get("end_time", 0)),
                    text=s.get("text", ""),
                    speaker=s.get("speaker")
                )
                for s in result.get("segments", [])
            ]
            
            return segments, blob_name
            
        except Exception as e:
            self.gcs.delete_audio(blob_name)
            raise
    
    async def analyze_emotions(self, segments: list[TranscriptSegment]) -> list[EmotionTag]:
        """Analyze emotions."""
        print(f"\n[Gemini] Analyzing emotions for {len(segments)} segments")
        
        transcript = "\n".join([
            f"[{i}] ({s.start_time:.1f}s - {s.end_time:.1f}s) {s.speaker or 'Speaker'}: {s.text}"
            for i, s in enumerate(segments)
        ])
        
        prompt = get_emotion_prompt(transcript)
        print(f"[Gemini] Emotion prompt:\n{prompt}...")
        
        try:
            async def do_analysis():
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=prompt)]
                        )
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_CONTEXT,
                        temperature=0.4,
                    )
                )
                return response.text
            
            response_text = await self._call_with_retry(do_analysis)
            print(f"[Gemini] Emotion response received")
            
            result = self._safe_parse(response_text, "emotions", "emotion_tags")
            
            tags = []
            for tag in result.get("emotion_tags", []):
                idx = int(tag.get("segment_index", 0))
                if 0 <= idx < len(segments):
                    seg = segments[idx]
                    tags.append(EmotionTag(
                        start_time=seg.start_time,
                        end_time=seg.end_time,
                        text=tag.get("text", seg.text),
                        emotion=tag.get("emotion", "neutral"),
                        confidence=float(tag.get("confidence", 0.7))
                    ))
            
            if not tags:
                print(f"[Gemini] No emotions parsed, using fallback")
                tags = [
                    EmotionTag(
                        start_time=s.start_time,
                        end_time=s.end_time,
                        text=s.text,
                        emotion="neutral",
                        confidence=0.5
                    )
                    for s in segments
                ]
            
            return tags
            
        except Exception as e:
            print(f"[Gemini] Emotion error: {e}\n{traceback.format_exc()}")
            return [
                EmotionTag(
                    start_time=s.start_time,
                    end_time=s.end_time,
                    text=s.text,
                    emotion="neutral",
                    confidence=0.5
                )
                for s in segments
            ]
    
    async def localize_to_hindi(self, segments: list[TranscriptSegment]) -> list[LocalizedSegment]:
        """Localize to Hindi."""
        print(f"\n[Gemini] Localizing {len(segments)} segments")
        
        transcript = "\n".join([f"[{i}] {s.text}" for i, s in enumerate(segments)])
        prompt = get_localization_prompt(transcript)
        
        try:
            async def do_localization():
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=prompt)]
                        )
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_CONTEXT,
                        temperature=0.5,
                    )
                )
                return response.text
            
            response_text = await self._call_with_retry(do_localization)
            print(f"[Gemini] Localization response received")
            
            result = self._safe_parse(response_text, "localization", "localized")
            
            localized = []
            for loc in result.get("localized", []):
                idx = int(loc.get("segment_index", 0))
                if 0 <= idx < len(segments):
                    seg = segments[idx]
                    localized.append(LocalizedSegment(
                        start_time=seg.start_time,
                        end_time=seg.end_time,
                        original=loc.get("original", seg.text),
                        localized_hindi=loc.get("hindi", seg.text)
                    ))
            
            if not localized:
                print(f"[Gemini] No localization parsed, using fallback")
                localized = [
                    LocalizedSegment(
                        start_time=s.start_time,
                        end_time=s.end_time,
                        original=s.text,
                        localized_hindi=s.text
                    )
                    for s in segments
                ]
            
            return localized
            
        except Exception as e:
            print(f"[Gemini] Localization error: {e}\n{traceback.format_exc()}")
            return [
                LocalizedSegment(
                    start_time=s.start_time,
                    end_time=s.end_time,
                    original=s.text,
                    localized_hindi=s.text
                )
                for s in segments
            ]
    
    async def extract_explanations(self, segments: list[TranscriptSegment]) -> list[ExplanationItem]:
        """Extract explanations."""
        print(f"\n[Gemini] Extracting explanations")
        
        transcript = "\n".join([s.text for s in segments])
        prompt = get_explanation_prompt(transcript)
        
        try:
            async def do_extraction():
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=prompt)]
                        )
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_CONTEXT,
                        temperature=0.4,
                    )
                )
                return response.text
            
            response_text = await self._call_with_retry(do_extraction)
            print(f"[Gemini] Explanation response received")
            
            result = self._safe_parse(response_text, "explanations", "explanations")
            
            return [
                ExplanationItem(
                    term=exp.get("term", ""),
                    explanation=exp.get("explanation", ""),
                    context=exp.get("context", "")
                )
                for exp in result.get("explanations", [])
                if exp.get("term")
            ]
            
        except Exception as e:
            print(f"[Gemini] Explanation error: {e}\n{traceback.format_exc()}")
            return []
    
    async def process_audio_complete(self, audio_path: str, filename: str) -> ProcessingResult:
        """Complete pipeline."""
        print(f"\n{'='*60}")
        print(f"[Pipeline] Processing: {filename}")
        print(f"{'='*60}\n")
        
        gcs_blob = None
        
        try:
            # Step 1: Transcribe
            print("[Pipeline] Step 1/4: Transcription")
            segments, gcs_blob = await self.transcribe_audio(audio_path, filename)
            
            # Clean GCS immediately
            if gcs_blob:
                self.gcs.delete_audio(gcs_blob)
                gcs_blob = None
            
            print(f"[Pipeline] ✓ Transcribed {len(segments)} segments")
            for i, s in enumerate(segments):
                print(f"   [{i}] {s.start_time:.1f}s-{s.end_time:.1f}s: {s.text[:60]}...")
            
            if not segments:
                raise ValueError("No segments transcribed")
            
            duration = max(s.end_time for s in segments)
            
            await asyncio.sleep(2)
            
            # Step 2: Emotions
            print("\n[Pipeline] Step 2/4: Emotion Analysis")
            emotions = await self.analyze_emotions(segments)
            print(f"[Pipeline] ✓ Got {len(emotions)} emotion tags")
            for e in emotions:
                print(f"   - {e.emotion} ({e.confidence:.0%}): {e.text[:40]}...")
            
            await asyncio.sleep(2)
            
            # Step 3: Localization
            print("\n[Pipeline] Step 3/4: Hindi Localization")
            localized = await self.localize_to_hindi(segments)
            print(f"[Pipeline] ✓ Localized {len(localized)} segments")
            for loc in localized:
                print(f"   - {loc.localized_hindi[:60]}...")
            
            await asyncio.sleep(2)
            
            # Step 4: Explanations
            print("\n[Pipeline] Step 4/4: Explanations")
            explanations = await self.extract_explanations(segments)
            print(f"[Pipeline] ✓ Got {len(explanations)} explanations")
            for exp in explanations:
                print(f"   - {exp.term}: {exp.explanation[:50]}...")
            
            print(f"\n{'='*60}")
            print(f"[Pipeline] ✅ SUCCESS!")
            print(f"{'='*60}\n")
            
            return ProcessingResult(
                status="success",
                filename=filename,
                duration_seconds=duration,
                transcript=segments,
                localized_hindi=localized,
                emotion_tags=emotions,
                explanations=explanations
            )
            
        finally:
            if gcs_blob:
                self.gcs.delete_audio(gcs_blob)

# Singleton
_processor: Optional[GeminiProcessor] = None
_current_model: str = config.GEMINI_MODEL

def get_processor() -> GeminiProcessor:
    global _processor
    if _processor is None:
        _processor = GeminiProcessor()
    return _processor

def reset_processor():
    global _processor
    _processor = None

def set_model(model: str):
    """Set the model to use. Resets processor if model changed."""
    global _processor, _current_model
    if model != _current_model:
        print(f"[Gemini] Switching model from {_current_model} to {model}")
        _current_model = model
        config.GEMINI_MODEL = model
        _processor = None  # Reset to reinitialize with new model