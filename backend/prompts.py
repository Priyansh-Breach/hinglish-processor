"""
Prompt templates for Hinglish audio processing with Gemini.
Using string.Template to avoid conflicts with JSON curly braces.
"""

from string import Template

SYSTEM_CONTEXT = """You are an expert linguist specializing in Hinglish (Hindi-English code-switching) 
spoken in India. You understand:
- Natural code-switching patterns between Hindi and English
- Indian slang, colloquialisms, and cultural references
- Emotional nuances in Indian speech patterns
- Regional variations in Hindi dialects

Your task is to analyze Hinglish audio and provide structured analysis."""


TRANSCRIPTION_PROMPT = """Listen to this audio carefully and transcribe it accurately.

IMPORTANT INSTRUCTIONS:
1. Transcribe EXACTLY what is spoken - preserve the code-switching between Hindi and English
2. Write Hindi words in Roman script (transliteration), NOT Devanagari
3. Keep English words as English
4. Identify different speakers if multiple people are talking (Speaker 1, Speaker 2, etc.)
5. Include timestamps for each segment (approximate start and end times in seconds)

OUTPUT FORMAT - Return ONLY valid JSON, no other text:
{
    "segments": [
        {
            "start_time": 0.0,
            "end_time": 3.5,
            "speaker": "Speaker 1",
            "text": "Yaar, main bohot confused hoon about this"
        },
        {
            "start_time": 3.5,
            "end_time": 7.0,
            "speaker": "Speaker 2", 
            "text": "Tension mat le, we'll figure it out"
        }
    ]
}

Transcribe the audio now:"""


# Using $transcript instead of {transcript} to avoid JSON brace conflicts
EMOTION_ANALYSIS_TEMPLATE = Template("""Analyze the emotional tone of each segment in this Hinglish transcript.

TRANSCRIPT:
$transcript

For each segment, identify the PRIMARY emotion from this list:
- casual (relaxed, everyday conversation)
- excited (enthusiastic, happy, energetic)
- frustrated (annoyed, irritated, fed up)
- stressed (anxious, worried, pressured)
- angry (upset, furious, aggressive)
- sad (unhappy, disappointed, melancholic)
- reassuring (calming, supportive, comforting)
- determined (focused, resolute, motivated)
- confused (uncertain, puzzled, questioning)
- sarcastic (ironic, mocking, sardonic)
- informative (neutral, presenting facts)
- enthusiastic (passionate, eager)
- neutral (no strong emotion)

Consider:
- Word choice and slang used
- Context of what's being said
- Cultural expressions and their emotional weight

OUTPUT FORMAT - Return ONLY valid JSON with this exact structure:
{
    "emotion_tags": [
        {
            "segment_index": 0,
            "text": "the text from segment",
            "emotion": "excited",
            "confidence": 0.85,
            "reasoning": "brief explanation"
        }
    ]
}

Analyze emotions now and return JSON:""")


LOCALIZATION_TEMPLATE = Template("""Convert this Hinglish transcript to natural Hindi (Devanagari script).

TRANSCRIPT:
$transcript

INSTRUCTIONS:
1. Convert to pure Hindi in Devanagari script
2. PRESERVE the original meaning, tone, and emotional intensity
3. Keep slang and colloquial expressions - translate them to Hindi equivalents, don't make it formal
4. If a concept is better expressed with the English word (like "project", "deadline"), 
   you can keep it but write in Devanagari (प्रोजेक्ट, डेडलाइन)
5. Maintain the casual/formal register of the original speech

EXAMPLES:
- "Yaar, chill kar" → "यार, शांत हो जा" (casual preserved)
- "That's crazy bro" → "यह तो पागलपन है भाई" (intensity preserved)
- "Main frustrated hoon" → "मैं परेशान हूँ" (emotion preserved)

OUTPUT FORMAT - Return ONLY valid JSON with this exact structure:
{
    "localized": [
        {
            "segment_index": 0,
            "original": "original text here",
            "hindi": "हिंदी में अनुवाद"
        }
    ]
}

Localize now and return JSON:""")


EXPLANATION_TEMPLATE = Template("""Identify slang, cultural terms, and expressions in this Hinglish transcript that might need explanation for non-native speakers.

TRANSCRIPT:
$transcript

Find terms that are:
1. Hindi slang or colloquialisms (yaar, jugaad, timepass, etc.)
2. Indian English expressions (prepone, do the needful, etc.)
3. Cultural references (chai-pani, setting, adjust, etc.)
4. Code-switched phrases with specific meaning
5. Regional expressions

For each term, provide:
- The term itself
- Clear explanation
- Cultural context

OUTPUT FORMAT - Return ONLY valid JSON with this exact structure:
{
    "explanations": [
        {
            "term": "Yaar",
            "explanation": "Casual term for friend/buddy, used to address someone informally",
            "context": "Common in North Indian Hindi, shows familiarity and friendship"
        }
    ]
}

Only include terms that genuinely need explanation. Don't explain common English words.
If there are no special terms to explain, return: {"explanations": []}

Identify terms now and return JSON:""")


def get_transcript_prompt() -> str:
    """Get the transcription prompt"""
    return TRANSCRIPTION_PROMPT


def get_emotion_prompt(transcript: str) -> str:
    """Get emotion analysis prompt with transcript inserted"""
    return EMOTION_ANALYSIS_TEMPLATE.substitute(transcript=transcript)


def get_localization_prompt(transcript: str) -> str:
    """Get localization prompt with transcript inserted"""
    return LOCALIZATION_TEMPLATE.substitute(transcript=transcript)


def get_explanation_prompt(transcript: str) -> str:
    """Get explanation prompt with transcript inserted"""
    return EXPLANATION_TEMPLATE.substitute(transcript=transcript)