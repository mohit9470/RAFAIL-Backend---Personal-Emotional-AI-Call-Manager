"""
Emotion Detection and Adaptive Response System for RAFAIL
"""
from typing import Dict, List
from models import EmotionAnalysis
from cerebras_engine import CerebrasEngine
from config import Emotion


class EmotionDetector:
    """Detects and analyzes caller emotions with adaptive response strategies"""
    
    def __init__(self):
        self.engine = CerebrasEngine()
        
        # Emotion-specific response strategies
        self.response_strategies = {
            Emotion.ANGRY: {
                "tone": "extra_soft",
                "pace": "slow",
                "strategy": "validate_deescalate",
                "template": "मैं समझ सकती हूँ कि ये आपके लिए बहुत ज़रूरी है, आप निश्चिंत रहें — मैं ये बात पूरी ज़िम्मेदारी से पहुँचा दूँगी।"
            },
            Emotion.SAD: {
                "tone": "warm_comforting",
                "pace": "slow",
                "strategy": "comfort_reassure",
                "template": "मैं आपकी बात समझती हूँ। कृपया निश्चिंत रहें, मैं आपका संदेश बहुत ध्यान से पहुँचा दूँगी।"
            },
            Emotion.STRESSED: {
                "tone": "calm_guiding",
                "pace": "moderate",
                "strategy": "calm_guide",
                "template": "कृपया घबराएं नहीं। मैं आपकी पूरी मदद करूँगी। आप निश्चिंत होकर बताइए।"
            },
            Emotion.HAPPY: {
                "tone": "friendly_professional",
                "pace": "normal",
                "strategy": "match_positive",
                "template": "बहुत अच्छा! मैं आपका संदेश तुरंत पहुँचा दूँगी।"
            },
            Emotion.URGENT: {
                "tone": "efficient_direct",
                "pace": "fast",
                "strategy": "efficient_action",
                "template": "मैं समझ गई। मैं इसे तुरंत प्राथमिकता से पहुँचाऊँगी।"
            },
            Emotion.CONFUSED: {
                "tone": "patient_clear",
                "pace": "slow",
                "strategy": "clarify_patiently",
                "template": "कोई बात नहीं, आप आराम से बताइए। मैं समझने की कोशिश करूँगी।"
            },
            Emotion.SILENT: {
                "tone": "gentle_prompting",
                "pace": "slow",
                "strategy": "gentle_prompt",
                "template": "क्या आप कुछ कहना चाहते हैं? मैं सुन रही हूँ।"
            },
            Emotion.NEUTRAL: {
                "tone": "professional_warm",
                "pace": "normal",
                "strategy": "standard_polite",
                "template": "कृपया बताइए, मैं आपकी कैसे सहायता करूँ?"
            }
        }
    
    def detect_emotion(self, user_input: str, conversation_context: str = "") -> EmotionAnalysis:
        """
        Detect emotion from caller's message
        
        Args:
            user_input: Caller's message
            conversation_context: Previous conversation context
        
        Returns:
            EmotionAnalysis object with detected emotion and strategy
        """
        # Use Cerebras engine for emotion analysis
        analysis_result = self.engine.analyze_emotion(user_input, conversation_context)
        
        emotion = analysis_result.get("emotion", "neutral")
        confidence = analysis_result.get("confidence", 0.5)
        indicators = analysis_result.get("indicators", [])
        
        # Get response strategy for the detected emotion
        strategy_info = self.response_strategies.get(emotion, self.response_strategies[Emotion.NEUTRAL])
        
        return EmotionAnalysis(
            primary_emotion=emotion,
            confidence=confidence,
            indicators=indicators,
            response_strategy=strategy_info["strategy"]
        )
    
    def get_adaptive_response_template(self, emotion: str) -> str:
        """
        Get response template based on detected emotion
        
        Args:
            emotion: Detected emotion
        
        Returns:
            Response template string
        """
        strategy = self.response_strategies.get(emotion, self.response_strategies[Emotion.NEUTRAL])
        return strategy["template"]
    
    def get_tone_adjustment(self, emotion: str) -> Dict[str, str]:
        """
        Get tone and pace adjustments based on emotion
        
        Args:
            emotion: Detected emotion
        
        Returns:
            Dictionary with tone and pace settings
        """
        strategy = self.response_strategies.get(emotion, self.response_strategies[Emotion.NEUTRAL])
        return {
            "tone": strategy["tone"],
            "pace": strategy["pace"]
        }
    
    def should_escalate(self, emotion: str, confidence: float) -> bool:
        """
        Determine if the call should be escalated based on emotion
        
        Args:
            emotion: Detected emotion
            confidence: Confidence level of detection
        
        Returns:
            True if call should be escalated
        """
        # Escalate if caller is very angry or in critical emotional state
        if emotion == Emotion.ANGRY and confidence > 0.8:
            return True
        
        # Check for multiple anger indicators
        return False
    
    def get_emotion_summary(self, emotions: List[EmotionAnalysis]) -> str:
        """
        Get summary of emotions throughout the call
        
        Args:
            emotions: List of detected emotions during call
        
        Returns:
            Summary string
        """
        if not emotions:
            return "Neutral"
        
        # Get the most recent emotion with highest confidence
        latest_emotion = max(emotions, key=lambda e: e.confidence)
        
        # Check if emotions changed significantly
        emotion_changes = len(set([e.primary_emotion for e in emotions]))
        
        if emotion_changes > 2:
            return f"{latest_emotion.primary_emotion.title()} (varied emotions throughout call)"
        else:
            return latest_emotion.primary_emotion.title()
