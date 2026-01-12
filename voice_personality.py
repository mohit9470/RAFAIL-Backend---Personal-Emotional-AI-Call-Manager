"""
TTS Voice Personality System for RAFAIL
Emotion-adaptive voice modulation with premium PA personality
"""
from typing import Dict, Optional, Tuple
from pydantic import BaseModel, Field
from events import EmotionState


# ============================================================================
# VOICE IDENTITY & PARAMETERS
# ============================================================================

class VoiceIdentity(BaseModel):
    """RAFAIL's core voice identity"""
    gender: str = "Female"
    age_tone: str = "23-28"
    accent: str = "Neutral Indian Hindi"
    personality: str = "Calm, caring, premium PA"
    description: str = "Startup founder's personal assistant, not call-center energy"


class VoiceParameters(BaseModel):
    """
    TTS configuration parameters for voice synthesis
    These map to standard TTS engine parameters
    """
    voice_name: str = "RAFAIL_HI_SOFT"
    language: str = "hi-IN"
    pitch: float = Field(default=-1.0, ge=-20.0, le=20.0)  # Semitones
    speed: float = Field(default=0.92, ge=0.5, le=2.0)  # Speed multiplier
    warmth: float = Field(default=0.85, ge=0.0, le=1.0)  # Warmth level
    clarity: float = Field(default=0.9, ge=0.0, le=1.0)  # Clarity level
    emotion_blend: bool = True
    breathiness: float = Field(default=0.2, ge=0.0, le=1.0)
    
    # Pausing parameters
    pause_between_sentences_ms: int = 400  # 300-500ms natural pause
    pause_after_question_ms: int = 600
    pause_for_emphasis_ms: int = 500


# ============================================================================
# EMOTION-ADAPTIVE VOICE MODULATION
# ============================================================================

class EmotionVoiceMapping(BaseModel):
    """Voice parameters for specific emotional state"""
    pitch: str  # ↓ (lower), → (normal), ↑ (higher)
    speed: str  # ↓↓ (much slower), ↓ (slower), → (normal), ↑ (faster)
    tone: str  # Description of tone quality
    
    # Numeric adjustments
    pitch_adjustment: float = 0.0  # Semitones to add/subtract
    speed_multiplier: float = 1.0  # Speed multiplier
    warmth_boost: float = 0.0  # Warmth adjustment
    pause_multiplier: float = 1.0  # Pause duration multiplier


class VoiceModulator:
    """
    Emotion-adaptive voice modulation system
    Adjusts RAFAIL's voice based on caller's emotional state
    """
    
    def __init__(self):
        self.base_params = VoiceParameters()
        self.identity = VoiceIdentity()
        
        # Emotion-based voice mappings
        self.emotion_mappings: Dict[EmotionState, EmotionVoiceMapping] = {
            EmotionState.ANGRY: EmotionVoiceMapping(
                pitch="↓",
                speed="↓",
                tone="Calm + grounding",
                pitch_adjustment=-2.0,
                speed_multiplier=0.85,
                warmth_boost=0.15,
                pause_multiplier=1.3
            ),
            EmotionState.SAD: EmotionVoiceMapping(
                pitch="↓",
                speed="↓↓",
                tone="Soft + warm",
                pitch_adjustment=-1.5,
                speed_multiplier=0.80,
                warmth_boost=0.20,
                pause_multiplier=1.5
            ),
            EmotionState.STRESSED: EmotionVoiceMapping(
                pitch="→",
                speed="↓",
                tone="Calm + guiding",
                pitch_adjustment=-0.5,
                speed_multiplier=0.88,
                warmth_boost=0.12,
                pause_multiplier=1.2
            ),
            EmotionState.URGENT: EmotionVoiceMapping(
                pitch="→",
                speed="↑",
                tone="Clear + focused",
                pitch_adjustment=0.0,
                speed_multiplier=1.05,
                warmth_boost=0.0,
                pause_multiplier=0.8
            ),
            EmotionState.HAPPY: EmotionVoiceMapping(
                pitch="↑",
                speed="→",
                tone="Friendly",
                pitch_adjustment=1.0,
                speed_multiplier=1.0,
                warmth_boost=0.10,
                pause_multiplier=0.9
            ),
            EmotionState.NEUTRAL: EmotionVoiceMapping(
                pitch="→",
                speed="→",
                tone="Professional",
                pitch_adjustment=0.0,
                speed_multiplier=1.0,
                warmth_boost=0.0,
                pause_multiplier=1.0
            ),
            EmotionState.CONFUSED: EmotionVoiceMapping(
                pitch="→",
                speed="↓",
                tone="Patient + clear",
                pitch_adjustment=-0.5,
                speed_multiplier=0.90,
                warmth_boost=0.08,
                pause_multiplier=1.3
            ),
            EmotionState.CALM: EmotionVoiceMapping(
                pitch="→",
                speed="→",
                tone="Warm + professional",
                pitch_adjustment=0.0,
                speed_multiplier=0.95,
                warmth_boost=0.05,
                pause_multiplier=1.0
            )
        }
    
    def get_voice_params(self, emotion: EmotionState) -> VoiceParameters:
        """
        Get adjusted voice parameters based on emotion
        
        Args:
            emotion: Current caller emotion state
        
        Returns:
            Adjusted VoiceParameters for TTS engine
        """
        # Get base parameters
        params = self.base_params.model_copy()
        
        # Get emotion mapping
        mapping = self.emotion_mappings.get(emotion, self.emotion_mappings[EmotionState.NEUTRAL])
        
        # Apply adjustments
        params.pitch += mapping.pitch_adjustment
        params.speed *= mapping.speed_multiplier
        params.warmth = min(1.0, params.warmth + mapping.warmth_boost)
        params.pause_between_sentences_ms = int(
            params.pause_between_sentences_ms * mapping.pause_multiplier
        )
        
        return params
    
    def get_tts_config(self, emotion: EmotionState, language: str = "hi-IN") -> Dict:
        """
        Get TTS engine configuration dictionary
        
        Args:
            emotion: Caller's emotional state
            language: Target language code
        
        Returns:
            TTS configuration dictionary
        """
        params = self.get_voice_params(emotion)
        params.language = language
        
        return {
            "voice_name": params.voice_name,
            "language": params.language,
            "pitch": params.pitch,
            "speed": params.speed,
            "warmth": params.warmth,
            "clarity": params.clarity,
            "emotion_blend": params.emotion_blend,
            "breathiness": params.breathiness,
            "pause_config": {
                "sentence": params.pause_between_sentences_ms,
                "question": params.pause_after_question_ms,
                "emphasis": params.pause_for_emphasis_ms
            }
        }


# ============================================================================
# TTS SAFETY RULES
# ============================================================================

class VoiceSafetyRules:
    """
    Voice safety rules to ensure RAFAIL never sounds inappropriate
    """
    
    @staticmethod
    def validate_text(text: str) -> Tuple[bool, Optional[str]]:
        """
        Validate text before TTS
        
        Returns:
            (is_valid, error_message)
        """
        # Check for sarcasm markers
        sarcasm_markers = ["yeah right", "sure sure", "oh really", "ऐसा क्या"]
        if any(marker in text.lower() for marker in sarcasm_markers):
            return False, "Potential sarcasm detected"
        
        # Check for laughter
        laughter_markers = ["haha", "lol", "hehe", "😂", "😄", "हाहा"]
        if any(marker in text.lower() for marker in laughter_markers):
            return False, "Laughter detected - not appropriate"
        
        # Check for rushed speech (too short pauses)
        if text.count('.') > 5 and len(text) < 100:
            return False, "Text appears rushed - add pauses"
        
        return True, None
    
    @staticmethod
    def add_natural_pauses(text: str, emotion: EmotionState) -> str:
        """
        Add SSML-style pause markers for natural speech
        
        Args:
            text: Input text
            emotion: Current emotion (affects pause duration)
        
        Returns:
            Text with pause markers
        """
        # For emotional states, add longer pauses
        if emotion in [EmotionState.ANGRY, EmotionState.SAD, EmotionState.STRESSED]:
            # Add 500ms pause after commas
            text = text.replace(',', ',<break time="500ms"/>')
            # Add 700ms pause after periods
            text = text.replace('।', '।<break time="700ms"/>')
            text = text.replace('.', '.<break time="700ms"/>')
        else:
            # Normal pauses
            text = text.replace(',', ',<break time="300ms"/>')
            text = text.replace('।', '।<break time="400ms"/>')
            text = text.replace('.', '.<break time="400ms"/>')
        
        return text


# ============================================================================
# SAMPLE TTS PROMPTS WITH EMOTION CONTEXT
# ============================================================================

class TTSPromptLibrary:
    """
    Pre-built TTS prompts with emotion and tone specifications
    """
    
    @staticmethod
    def get_greeting(emotion: Optional[EmotionState] = None) -> Dict:
        """Get greeting with appropriate emotion context"""
        if emotion == EmotionState.ANGRY:
            return {
                "text": "नमस्ते, मैं RAFail बोल रही हूँ। मैं समझती हूँ कि आपकी बात ज़रूरी है। कृपया बताइए, मैं आपकी कैसे मदद करूँ?",
                "tone": "grounding",
                "emotion": "empathy"
            }
        else:
            return {
                "text": "नमस्ते, मैं RAFail बोल रही हूँ। अभी Sir थोड़े व्यस्त हैं, लेकिन मैं उनकी तरफ़ से आपकी पूरी मदद कर सकती हूँ।",
                "tone": "warm, soft",
                "emotion": "neutral"
            }
    
    @staticmethod
    def get_deescalation() -> Dict:
        """Angry caller de-escalation"""
        return {
            "text": "मैं आपकी बात समझ रही हूँ, और मैं चाहती हूँ कि आपकी चिंता सही तरीके से पहुँचे।",
            "tone": "grounding",
            "emotion": "empathy"
        }
    
    @staticmethod
    def get_comfort() -> Dict:
        """Sad caller comfort"""
        return {
            "text": "मैं आपकी बात समझती हूँ। कृपया निश्चिंत रहें, मैं आपका संदेश बहुत ध्यान से पहुँचा दूँगी।",
            "tone": "soft + warm",
            "emotion": "comfort"
        }
    
    @staticmethod
    def get_clarification() -> Dict:
        """Confused caller clarification"""
        return {
            "text": "कोई बात नहीं, आप आराम से बताइए। मैं समझने की कोशिश करूँगी।",
            "tone": "patient + clear",
            "emotion": "supportive"
        }


# ============================================================================
# GLOBAL VOICE MODULATOR INSTANCE
# ============================================================================

voice_modulator = VoiceModulator()
voice_safety = VoiceSafetyRules()
tts_prompts = TTSPromptLibrary()
