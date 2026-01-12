"""
Audio Processing Pipeline with Noise Suppression for RAFAIL
Makes RAFAIL sound like she's in a quiet room, even when caller isn't
"""
from typing import Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from enum import Enum
import time


# ============================================================================
# NOISE TYPES
# ============================================================================

class NoiseType(str, Enum):
    """Types of background noise"""
    TRAFFIC = "traffic"
    FAN_AC = "fan_ac"
    CROWD = "crowd"
    KEYBOARD = "keyboard"
    WIND = "wind"
    ECHO = "echo"
    CLEAN = "clean"
    UNKNOWN = "unknown"


class NoiseLevel(str, Enum):
    """Noise intensity levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"


# ============================================================================
# AUDIO PROCESSING CONFIGURATION
# ============================================================================

class NoiseSuppressionConfig(BaseModel):
    """Configuration for noise suppression"""
    enabled: bool = True
    mode: Literal["adaptive", "aggressive", "conservative"] = "adaptive"
    aggressiveness: float = Field(default=0.75, ge=0.0, le=1.0)
    echo_cancellation: bool = True
    auto_gain_control: bool = True
    voice_isolation: bool = True
    
    # Advanced settings
    low_freq_attenuation: float = 0.8  # For traffic noise
    transient_suppression: float = 0.9  # For keyboard clicks
    dynamic_gating: bool = True  # For wind noise


class AudioQualityMetrics(BaseModel):
    """Real-time audio quality metrics"""
    noise_level: NoiseLevel
    noise_type: NoiseType
    signal_to_noise_ratio: float = 0.0  # dB
    voice_clarity: float = Field(default=0.0, ge=0.0, le=1.0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Detection flags
    has_echo: bool = False
    has_clipping: bool = False
    volume_too_low: bool = False
    volume_too_high: bool = False


# ============================================================================
# AUDIO PROCESSING PIPELINE
# ============================================================================

class AudioProcessor:
    """
    Complete audio processing pipeline
    
    Flow: Incoming Audio → VAD → Noise Classification → Spectral Reduction
          → Echo Cancellation → Gain Control → Clean Audio
    """
    
    def __init__(self, config: Optional[NoiseSuppressionConfig] = None):
        self.config = config or NoiseSuppressionConfig()
        self.current_metrics: Optional[AudioQualityMetrics] = None
    
    def process_audio_chunk(
        self,
        audio_data: bytes,
        sample_rate: int = 16000
    ) -> Dict[str, Any]:
        """
        Process incoming audio chunk
        
        Args:
            audio_data: Raw audio bytes
            sample_rate: Audio sample rate in Hz
        
        Returns:
            Processing results with cleaned audio and metrics
        """
        # Step 1: Voice Activity Detection (VAD)
        has_voice = self._detect_voice_activity(audio_data)
        
        if not has_voice:
            return {
                "has_voice": False,
                "processed_audio": None,
                "metrics": None
            }
        
        # Step 2: Analyze audio quality
        metrics = self._analyze_audio_quality(audio_data)
        self.current_metrics = metrics
        
        # Step 3: Classify noise type
        noise_type = self._classify_noise(audio_data, metrics)
        metrics.noise_type = noise_type
        
        # Step 4: Apply noise reduction based on type
        cleaned_audio = self._apply_noise_reduction(
            audio_data,
            noise_type,
            metrics.noise_level
        )
        
        # Step 5: Echo cancellation
        if self.config.echo_cancellation and metrics.has_echo:
            cleaned_audio = self._cancel_echo(cleaned_audio)
        
        # Step 6: Auto gain control
        if self.config.auto_gain_control:
            cleaned_audio = self._normalize_gain(cleaned_audio, metrics)
        
        return {
            "has_voice": True,
            "processed_audio": cleaned_audio,
            "metrics": metrics,
            "requires_confirmation": self._should_confirm(metrics)
        }
    
    def _detect_voice_activity(self, audio_data: bytes) -> bool:
        """
        Voice Activity Detection (VAD)
        
        Returns True if human voice detected
        """
        # In production, use WebRTC VAD, Azure Voice Detection, or similar
        # This is a placeholder
        return len(audio_data) > 0  # Simplified
    
    def _analyze_audio_quality(self, audio_data: bytes) -> AudioQualityMetrics:
        """
        Analyze incoming audio quality
        
        Returns metrics about noise, clarity, and issues
        """
        # In production, use actual audio analysis libraries
        # (librosa, scipy, soundfile, etc.)
        
        # Placeholder metrics
        metrics = AudioQualityMetrics(
            noise_level=NoiseLevel.LOW,
            noise_type=NoiseType.UNKNOWN,
            signal_to_noise_ratio=20.0,
            voice_clarity=0.8,
            confidence=0.85
        )
        
        return metrics
    
    def _classify_noise(
        self,
        audio_data: bytes,
        metrics: AudioQualityMetrics
    ) -> NoiseType:
        """
        Classify type of background noise
        
        Different noise types require different suppression strategies
        """
        # In production, use ML-based noise classification
        # (trained on different noise types)
        
        # Placeholder logic
        if metrics.noise_level == NoiseLevel.NONE:
            return NoiseType.CLEAN
        
        # Simple heuristics (replace with real classifier)
        return NoiseType.UNKNOWN
    
    def _apply_noise_reduction(
        self,
        audio_data: bytes,
        noise_type: NoiseType,
        noise_level: NoiseLevel
    ) -> bytes:
        """
        Apply noise reduction based on noise type
        
        Strategy mapping:
        - TRAFFIC → Low-frequency attenuation
        - FAN_AC → Continuous noise removal
        - CROWD → Voice isolation
        - KEYBOARD → Transient suppression
        - WIND → Dynamic gating
        - ECHO → Echo cancellation
        """
        if not self.config.enabled:
            return audio_data
        
        # In production, use:
        # - WebRTC Noise Suppression
        # - RNNoise (https://github.com/xiph/rnnoise)
        # - Krisp-style DSP
        # - Azure Audio Enhancement
        # - Twilio Media Streams + processing
        
        # Apply strategy based on noise type
        if noise_type == NoiseType.TRAFFIC:
            return self._attenuate_low_freq(audio_data)
        
        elif noise_type == NoiseType.FAN_AC:
            return self._remove_continuous_noise(audio_data)
        
        elif noise_type == NoiseType.CROWD:
            return self._isolate_voice(audio_data)
        
        elif noise_type == NoiseType.KEYBOARD:
            return self._suppress_transients(audio_data)
        
        elif noise_type == NoiseType.WIND:
            return self._apply_dynamic_gating(audio_data)
        
        # Default: spectral subtraction
        return audio_data  # Placeholder
    
    def _attenuate_low_freq(self, audio_data: bytes) -> bytes:
        """Low-frequency attenuation for traffic noise"""
        # High-pass filter to remove rumble
        return audio_data  # Placeholder
    
    def _remove_continuous_noise(self, audio_data: bytes) -> bytes:
        """Continuous noise removal for fan/AC"""
        # Spectral subtraction or Wiener filtering
        return audio_data  # Placeholder
    
    def _isolate_voice(self, audio_data: bytes) -> bytes:
        """Voice isolation for crowd noise"""
        # Beamforming or voice-focused filtering
        return audio_data  # Placeholder
    
    def _suppress_transients(self, audio_data: bytes) -> bytes:
        """Transient suppression for keyboard clicks"""
        # Transient gate or click removal
        return audio_data  # Placeholder
    
    def _apply_dynamic_gating(self, audio_data: bytes) -> bytes:
        """Dynamic gating for wind noise"""
        # Noise gate with adaptive threshold
        return audio_data  # Placeholder
    
    def _cancel_echo(self, audio_data: bytes) -> bytes:
        """
        Echo cancellation
        
        Removes echo/reverb from call
        """
        # In production, use acoustic echo cancellation (AEC)
        return audio_data  # Placeholder
    
    def _normalize_gain(
        self,
        audio_data: bytes,
        metrics: AudioQualityMetrics
    ) -> bytes:
        """
        Auto gain control (AGC)
        
        Normalizes volume for consistent loudness
        """
        # Adjust gain based on volume level
        if metrics.volume_too_low:
            # Increase gain
            pass
        elif metrics.volume_too_high:
            # Decrease gain / apply compression
            pass
        
        return audio_data  # Placeholder
    
    def _should_confirm(self, metrics: AudioQualityMetrics) -> bool:
        """
        Determine if RAFAIL should confirm what she heard
        
        Returns True if audio quality is poor
        """
        if metrics.noise_level in [NoiseLevel.HIGH, NoiseLevel.EXTREME]:
            return True
        
        if metrics.voice_clarity < 0.5:
            return True
        
        if metrics.signal_to_noise_ratio < 10.0:
            return True
        
        return False


# ============================================================================
# SMART BEHAVIOR FOR NOISY ENVIRONMENTS
# ============================================================================

class NoisyEnvironmentBehavior:
    """
    RAFAIL's adaptive behavior when call quality is poor
    
    Key principle: If noise is HIGH, adjust conversation strategy
    """
    
    def __init__(self):
        self.audio_processor = AudioProcessor()
    
    def get_adaptive_response(
        self,
        metrics: AudioQualityMetrics,
        language: str = "hi"
    ) -> Dict[str, Any]:
        """
        Get adaptive response based on audio quality
        
        Returns behavior adjustments for RAFAIL
        """
        adjustments = {
            "slow_speech": False,
            "shorter_sentences": False,
            "repeat_critical_info": False,
            "ask_to_repeat": False,
            "suggest_quiet_location": False
        }
        
        # HIGH noise → Slow down and simplify
        if metrics.noise_level == NoiseLevel.HIGH:
            adjustments["slow_speech"] = True
            adjustments["shorter_sentences"] = True
            adjustments["repeat_critical_info"] = True
        
        # EXTREME noise → Ask to move
        elif metrics.noise_level == NoiseLevel.EXTREME:
            adjustments["slow_speech"] = True
            adjustments["shorter_sentences"] = True
            adjustments["suggest_quiet_location"] = True
        
        # Low clarity → Confirm more
        if metrics.voice_clarity < 0.5:
            adjustments["repeat_critical_info"] = True
            adjustments["ask_to_repeat"] = True
        
        return adjustments
    
    def get_noise_acknowledgment(
        self,
        metrics: AudioQualityMetrics,
        language: str = "hi"
    ) -> Optional[str]:
        """
        Get phrase to acknowledge noise (use sparingly)
        
        Only when noise is very high
        """
        if metrics.noise_level not in [NoiseLevel.HIGH, NoiseLevel.EXTREME]:
            return None
        
        phrases = {
            "hi": "थोड़ा शोर है, इसलिए मैं नाम एक बार कन्फ़र्म कर लूँ…",
            "en": "There's a bit of background noise, so let me confirm that…",
            "hinglish": "थोड़ा noise है, so मैं confirm कर लूँ…"
        }
        
        return phrases.get(language, phrases["hi"])
    
    def get_repeat_request(self, language: str = "hi") -> str:
        """Get polite phrase to ask caller to repeat"""
        phrases = {
            "hi": "माफ़ कीजिए, आख़िरी शब्द साफ़ नहीं आया। कृपया दोबारा बताइए?",
            "en": "I'm sorry, I didn't catch that last part clearly. Could you please repeat?",
            "hinglish": "Sorry, last part clear नहीं आया। Please repeat कर सकते हैं?"
        }
        
        return phrases.get(language, phrases["hi"])
    
    def get_quiet_location_suggestion(self, language: str = "hi") -> str:
        """Politely suggest moving to quieter location"""
        phrases = {
            "hi": "क्या आप किसी शांत जगह से बात कर सकते हैं? इससे मैं आपकी बात बेहतर समझ पाऊँगी।",
            "en": "Could you possibly move to a quieter location? It would help me understand you better.",
            "hinglish": "क्या आप quiet place से call कर सकते हैं? Better समझ पाऊँगी।"
        }
        
        return phrases.get(language, phrases["hi"])


# ============================================================================
# SILENCE & INTERRUPTION DETECTION
# ============================================================================

class SilenceDetector:
    """
    Detects silence and handles appropriately
    
    Silence rules:
    - > 1.5s → Gentle prompt
    - > 4s → Re-prompt
    - > 7s → Polite exit
    """
    
    def __init__(self):
        self.silence_start: Optional[float] = None
        self.last_voice_timestamp: float = time.time()
    
    def update(self, has_voice: bool) -> Dict[str, Any]:
        """
        Update silence tracker
        
        Args:
            has_voice: Whether voice detected in current chunk
        
        Returns:
            Action to take based on silence duration
        """
        current_time = time.time()
        
        if has_voice:
            # Voice detected - reset
            self.last_voice_timestamp = current_time
            self.silence_start = None
            return {"action": "none"}
        
        # No voice - check duration
        if self.silence_start is None:
            self.silence_start = current_time
        
        silence_duration = current_time - self.last_voice_timestamp
        
        # Determine action based on duration
        if silence_duration > 7.0:
            return {
                "action": "polite_exit",
                "duration": silence_duration
            }
        elif silence_duration > 4.0:
            return {
                "action": "re_prompt",
                "duration": silence_duration
            }
        elif silence_duration > 1.5:
            return {
                "action": "gentle_prompt",
                "duration": silence_duration
            }
        
        return {"action": "wait"}
    
    def get_prompt(self, action: str, language: str = "hi") -> Optional[str]:
        """Get appropriate prompt based on action"""
        if action == "gentle_prompt":
            prompts = {
                "hi": "जी, मैं सुन रही हूँ। कृपया बताइए।",
                "en": "Yes, I'm listening. Please go ahead.",
                "hinglish": "हाँ, मैं सुन रही हूँ। Please continue।"
            }
            return prompts.get(language, prompts["hi"])
        
        elif action == "re_prompt":
            prompts = {
                "hi": "क्या आप कुछ कहना चाहते हैं? मैं यहाँ हूँ।",
                "en": "Is there something you'd like to say? I'm here.",
                "hinglish": "कुछ कहना चाहते हैं? मैं here हूँ।"
            }
            return prompts.get(language, prompts["hi"])
        
        elif action == "polite_exit":
            prompts = {
                "hi": "अगर आप बाद में बात करना चाहें, तो कृपया दोबारा कॉल करें। धन्यवाद।",
                "en": "If you'd like to speak later, please feel free to call again. Thank you.",
                "hinglish": "अगर बाद में बात करना चाहें, तो please call करें। Thank you।"
            }
            return prompts.get(language, prompts["hi"])
        
        return None


# ============================================================================
# GLOBAL INSTANCES
# ============================================================================

audio_processor = AudioProcessor()
noisy_behavior = NoisyEnvironmentBehavior()
silence_detector = SilenceDetector()
