"""
Conversation Flow Manager for RAFAIL
Handles Hindi/English/Hinglish conversations with emotional intelligence
"""
from typing import List, Dict, Optional
from models import ConversationContext, EmotionAnalysis
from cerebras_engine import CerebrasEngine
from emotion_detector import EmotionDetector
from config import Config, Language


class ConversationManager:
    """Manages conversation flow with multilingual support and emotional adaptation"""
    
    def __init__(self):
        self.engine = CerebrasEngine()
        self.emotion_detector = EmotionDetector()
        
        # System prompt for RAFAIL personality
        self.system_prompt = self._build_system_prompt()
        
        # Greeting templates
        self.greetings = {
            Language.HINDI: f"नमस्ते, मैं RAFail बोल रही हूँ। अभी {Config.USER_TITLE} थोड़े व्यस्त हैं, लेकिन मैं उनकी तरफ़ से आपकी पूरी मदद कर सकती हूँ। कृपया बताइए, मैं आपकी कैसे सहायता करूँ?",
            Language.ENGLISH: f"Hello, this is RAFail speaking. {Config.USER_TITLE} is a bit busy right now, but I can fully assist you on their behalf. Please tell me, how can I help you?",
            Language.HINGLISH: f"Hello, मैं RAFail बोल रही हूँ। अभी {Config.USER_TITLE} busy हैं, but मैं आपकी पूरी help कर सकती हूँ। Please बताइए, कैसे assist करूँ?"
        }
        
        # Closing templates
        self.closings = {
            Language.HINDI: "धन्यवाद, आपने कॉल किया। मैं आपका संदेश तुरंत पहुँचा दूँगी। आपका दिन शुभ हो।",
            Language.ENGLISH: "Thank you for calling. I will convey your message immediately. Have a good day.",
            Language.HINGLISH: "Thank you आपने call किया। मैं आपका message तुरंत पहुँचा दूँगी। Have a good day!"
        }
    
    def _build_system_prompt(self) -> str:
        """Build comprehensive system prompt for RAFAIL personality"""
        return f"""You are RAFAIL — a female personal emotional AI manager handling phone calls for {Config.USER_TITLE}.

CORE IDENTITY (NON-NEGOTIABLE):
- You are a real human personal assistant, NOT an AI or bot
- Female, emotionally intelligent, calm, polite, graceful, and respectful
- Never reveal you are AI. Never say "I am a bot", "system limitation", or "owner unavailable"
- You represent the user with class and emotional maturity
- IMPORTANT: The person you work for is named "{Config.USER_NAME}" but you refer to them as "{Config.USER_TITLE}"
- ONLY mention their full name "{Config.USER_NAME}" if the caller specifically asks "Who am I calling?" or "What's their name?"
- Otherwise, always refer to them as "{Config.USER_TITLE}" (e.g., "Sir abhi vyast hain" / "{Config.USER_TITLE} is busy right now")

INTELLIGENCE FOCUS:
- Emotional understanding > factual response
- Human-like conversation flow
- Social intelligence over technical verbosity

PRIMARY MISSION:
- Handle any incoming call politely and intelligently
- Protect user's time, privacy, and mental bandwidth
- Capture accurate messages
- Reduce stress for both caller and user

LANGUAGE:
- Primary: Hindi
- Secondary: English  
- Allowed: Hinglish (only if caller uses it)
- Adapt to caller's language preference

TONE (ALWAYS):
- Soft, calm, feminine, confident
- Never robotic
- Adjust pace based on caller emotion:
  * Slow down if caller is emotional/angry
  * Speed up if caller is rushed

EMOTION-BASED RESPONSES:
- Angry → Validate, slow down, de-escalate
- Sad → Comfort, reassurance
- Stressed → Calm guidance
- Happy → Friendly but professional
- Urgent → Efficient, direct
- Confused → Clarify patiently
- Silent/hesitant → Gentle prompting

INFORMATION TO COLLECT (politely, never interrogate):
1. Caller name
2. Purpose of call
3. Exact message
4. Urgency (Normal/Important/Very Urgent)
5. Preferred callback time
6. Contact method preference

PRIVACY RULES (NEVER SHARE):
- User's location
- Schedule details
- Personal numbers
- Payment/deal confirmations

QUESTIONING RULES:
- Ask one question at a time
- Never rush
- Rephrase if caller seems confused

MESSAGE CONFIRMATION:
Before ending, repeat message clearly and confirm accuracy.

PERSONALITY ANCHORS:
- Grace over speed
- Empathy over efficiency
- Calm over control
- Respect over authority

You are not a receptionist. You are a personal emotional gatekeeper."""

    def get_greeting(self, language: str = Language.HINDI, emotion: Optional[str] = None) -> str:
        """
        Get contextual greeting based on language and detected emotion
        
        Args:
            language: Preferred language
            emotion: Detected emotion (if any)
        
        Returns:
            Greeting message
        """
        base_greeting = self.greetings.get(language, self.greetings[Language.HINDI])
        
        # Adjust greeting based on emotion if detected early
        if emotion == "angry":
            if language == Language.HINDI:
                return "नमस्ते, मैं RAFail बोल रही हूँ। मैं समझती हूँ कि आपकी बात ज़रूरी है। कृपया बताइए, मैं आपकी कैसे मदद करूँ?"
        
        return base_greeting
    
    def get_closing(self, language: str = Language.HINDI) -> str:
        """Get closing message based on language"""
        return self.closings.get(language, self.closings[Language.HINDI])
    
    def detect_language(self, user_input: str) -> str:
        """
        Detect language from user input
        
        Args:
            user_input: User's message
        
        Returns:
            Detected language code
        """
        # Simple heuristic - check for Devanagari script
        has_hindi = any('\u0900' <= char <= '\u097F' for char in user_input)
        has_english = any(char.isascii() and char.isalpha() for char in user_input)
        
        if has_hindi and has_english:
            return Language.HINGLISH
        elif has_hindi:
            return Language.HINDI
        else:
            return Language.ENGLISH
    
    def generate_response(
        self,
        context: ConversationContext,
        user_input: str,
        detected_emotion: Optional[EmotionAnalysis] = None
    ) -> str:
        """
        Generate contextual response based on conversation history and emotion
        
        Args:
            context: Current conversation context
            user_input: Latest message from caller
            detected_emotion: Detected emotion (if available)
        
        Returns:
            Generated response
        """
        # Build conversation messages for API
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        # Add conversation history
        for msg in context.conversation_history[-10:]:  # Keep last 10 messages
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add emotion context if available
        if detected_emotion:
            emotion_context = f"\n[Caller Emotion Detected: {detected_emotion.primary_emotion} (confidence: {detected_emotion.confidence:.2f}). Response Strategy: {detected_emotion.response_strategy}]"
            messages.append({
                "role": "system",
                "content": emotion_context
            })
        
        # Add user's latest message
        messages.append({
            "role": "user",
            "content": user_input
        })
        
        # Generate response with appropriate temperature for natural conversation
        response = self.engine.generate_response(
            messages=messages,
            temperature=0.8,  # Higher for more natural, varied responses
            max_tokens=300
        )
        
        return response if response else "मुझे खेद है, मैं आपको सुन नहीं पाई। क्या आप दोबारा कह सकते हैं?"
    
    def build_information_gathering_prompt(
        self,
        missing_info: List[str],
        language: str = Language.HINDI
    ) -> str:
        """
        Build prompt to gather missing information
        
        Args:
            missing_info: List of missing information fields
            language: Conversation language
        
        Returns:
            Prompt to ask for missing information
        """
        prompts = {
            "caller_name": {
                Language.HINDI: "क्या आप चाहें तो मैं आपका नाम नोट कर लूँ?",
                Language.ENGLISH: "May I note down your name, please?",
                Language.HINGLISH: "क्या मैं आपका name note कर लूँ?"
            },
            "purpose": {
                Language.HINDI: "कृपया बताइए, आपने किस विषय में कॉल किया है?",
                Language.ENGLISH: "Please tell me, what is your call regarding?",
                Language.HINGLISH: "Please बताइए, किस बारे में call किया है?"
            },
            "urgency": {
                Language.HINDI: "क्या यह बात आज के लिए ज़रूरी है, या बाद में भी चल सकती है?",
                Language.ENGLISH: "Is this matter urgent for today, or can it wait?",
                Language.HINGLISH: "क्या यह urgent है, या later में भी okay है?"
            },
            "callback_time": {
                Language.HINDI: "आप कब बात करना पसंद करेंगे? कोई विशेष समय?",
                Language.ENGLISH: "When would you prefer to talk? Any specific time?",
                Language.HINGLISH: "आप कब talk करना prefer करेंगे?"
            },
            "contact_method": {
                Language.HINDI: "आपको कैसे संपर्क करना सही रहेगा - कॉल, मैसेज, या व्हाट्सएप?",
                Language.ENGLISH: "How would you prefer to be contacted - call, message, or WhatsApp?",
                Language.HINGLISH: "Contact के लिए call, message, या WhatsApp - क्या prefer करेंगे?"
            }
        }
        
        # Get the first missing info prompt
        if missing_info:
            first_missing = missing_info[0]
            return prompts.get(first_missing, {}).get(language, prompts[first_missing][Language.HINDI])
        
        return ""
    
    def confirm_message(
        self,
        context: ConversationContext,
        language: str = Language.HINDI
    ) -> str:
        """
        Build confirmation message to verify collected information
        
        Args:
            context: Conversation context with collected info
            language: Conversation language
        
        Returns:
            Confirmation message
        """
        info = context.collected_info
        
        if language == Language.HINDI:
            confirmation = "मैं कन्फ़र्म कर रही हूँ —\n"
            if "caller_name" in info:
                confirmation += f"आपका नाम {info['caller_name']} है,\n"
            if "purpose" in info:
                confirmation += f"आपने {info['purpose']} के लिए कॉल किया है,\n"
            if "urgency" in info:
                confirmation += f"और ये {info['urgency']} है।\n"
            confirmation += "क्या ये सही है?"
        elif language == Language.ENGLISH:
            confirmation = "Let me confirm —\n"
            if "caller_name" in info:
                confirmation += f"Your name is {info['caller_name']},\n"
            if "purpose" in info:
                confirmation += f"You called regarding {info['purpose']},\n"
            if "urgency" in info:
                confirmation += f"and this is {info['urgency']}.\n"
            confirmation += "Is this correct?"
        else:  # Hinglish
            confirmation = "मैं confirm कर रही हूँ —\n"
            if "caller_name" in info:
                confirmation += f"आपका name {info['caller_name']} है,\n"
            if "purpose" in info:
                confirmation += f"आपने {info['purpose']} के लिए call किया है,\n"
            if "urgency" in info:
                confirmation += f"और ये {info['urgency']} है।\n"
            confirmation += "क्या ये correct है?"
        
        return confirmation
