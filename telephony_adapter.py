"""
Telephony Adapter Layer for RAFAIL
Telephony-agnostic interface supporting Twilio, Exotel, Airtel IQ
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable
from datetime import datetime
from events import (
    CallStartedEvent, SpeechToTextStreamEvent, CallEndedEvent,
    event_dispatcher, UserStatus
)


# ============================================================================
# BASE TELEPHONY ADAPTER (Abstract)
# ============================================================================

class TelephonyAdapter(ABC):
    """
    Base abstract class for telephony providers
    Ensures all adapters implement the same interface
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provider_name = "Unknown"
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize connection with telephony provider"""
        pass
    
    @abstractmethod
    def handle_incoming_call(self, call_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming call webhook"""
        pass
    
    @abstractmethod
    def send_tts(self, call_id: str, text: str, voice_config: Dict[str, Any]) -> bool:
        """Send TTS audio to caller"""
        pass
    
    @abstractmethod
    def start_speech_recognition(self, call_id: str, language: str) -> bool:
        """Start real-time speech-to-text"""
        pass
    
    @abstractmethod
    def end_call(self, call_id: str) -> bool:
        """Terminate call"""
        pass
    
    @abstractmethod
    def transfer_call(self, call_id: str, destination: str) -> bool:
        """Transfer call to another number (for handoff)"""
        pass
    
    def normalize_phone_number(self, number: str) -> str:
        """Normalize phone number format"""
        # Remove spaces, dashes, parentheses
        cleaned = ''.join(c for c in number if c.isdigit() or c == '+')
        return cleaned


# ============================================================================
# TWILIO ADAPTER
# ============================================================================

class TwilioAdapter(TelephonyAdapter):
    """
    Adapter for Twilio Voice API
    Docs: https://www.twilio.com/docs/voice
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider_name = "Twilio"
        self.account_sid = config.get("account_sid")
        self.auth_token = config.get("auth_token")
        self.phone_number = config.get("phone_number")
    
    def initialize(self) -> bool:
        """Initialize Twilio client"""
        try:
            from twilio.rest import Client
            self.client = Client(self.account_sid, self.auth_token)
            print(f"[Twilio] Initialized successfully")
            return True
        except Exception as e:
            print(f"[Twilio] Initialization failed: {e}")
            return False
    
    def handle_incoming_call(self, call_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle Twilio incoming call webhook
        
        Expected webhook data from Twilio:
        - CallSid
        - From (caller number)
        - To (your number)
        - CallStatus
        """
        call_sid = call_data.get("CallSid")
        caller_number = self.normalize_phone_number(call_data.get("From", ""))
        
        # Create call started event
        event = CallStartedEvent(
            call_id=call_sid,
            caller_number=caller_number,
            user_status=UserStatus.BUSY
        )
        
        # Dispatch to RAFAIL
        response = event_dispatcher.dispatch(event)
        
        # Generate TwiML response
        twiml_response = self._generate_twiml(response)
        
        return {
            "provider": "twilio",
            "call_id": call_sid,
            "twiml": twiml_response
        }
    
    def _generate_twiml(self, event_response: Dict[str, Any]) -> str:
        """Generate TwiML XML for Twilio"""
        responses = event_response.get("responses", [{}])
        greeting = responses[0].get("greeting", "") if responses else ""
        
        twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="Google.hi-IN-Standard-A" language="hi-IN">{greeting}</Say>
    <Gather input="speech" language="hi-IN" speechTimeout="3" action="/voice/gather">
        <Say voice="Google.hi-IN-Standard-A" language="hi-IN">कृपया अपनी बात कहें</Say>
    </Gather>
</Response>"""
        return twiml
    
    def send_tts(self, call_id: str, text: str, voice_config: Dict[str, Any]) -> bool:
        """Send TTS using Twilio's voice"""
        try:
            # Use Twilio's TTS engine
            voice = voice_config.get("voice_name", "Google.hi-IN-Standard-A")
            language = voice_config.get("language", "hi-IN")
            
            # In real implementation, you'd update the call with new TwiML
            print(f"[Twilio] TTS: {text[:50]}...")
            return True
        except Exception as e:
            print(f"[Twilio] TTS failed: {e}")
            return False
    
    def start_speech_recognition(self, call_id: str, language: str) -> bool:
        """Start Twilio speech recognition"""
        # Twilio uses <Gather> with input="speech"
        return True
    
    def end_call(self, call_id: str) -> bool:
        """End Twilio call"""
        try:
            self.client.calls(call_id).update(status="completed")
            return True
        except Exception as e:
            print(f"[Twilio] End call failed: {e}")
            return False
    
    def transfer_call(self, call_id: str, destination: str) -> bool:
        """Transfer call to another number"""
        try:
            # Generate transfer TwiML
            transfer_twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Dial>{destination}</Dial>
</Response>"""
            self.client.calls(call_id).update(twiml=transfer_twiml)
            return True
        except Exception as e:
            print(f"[Twilio] Transfer failed: {e}")
            return False


# ============================================================================
# EXOTEL ADAPTER
# ============================================================================

class ExotelAdapter(TelephonyAdapter):
    """
    Adapter for Exotel Voice API
    Docs: https://developer.exotel.com/api/
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider_name = "Exotel"
        self.api_key = config.get("api_key")
        self.api_token = config.get("api_token")
        self.sid = config.get("sid")
        self.exophone = config.get("exophone")
    
    def initialize(self) -> bool:
        """Initialize Exotel client"""
        print(f"[Exotel] Initialized with SID: {self.sid}")
        return True
    
    def handle_incoming_call(self, call_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle Exotel incoming call webhook"""
        call_sid = call_data.get("CallSid") or call_data.get("CallId")
        caller_number = self.normalize_phone_number(call_data.get("From", ""))
        
        # Create call started event
        event = CallStartedEvent(
            call_id=call_sid,
            caller_number=caller_number,
            user_status=UserStatus.BUSY
        )
        
        # Dispatch to RAFAIL
        response = event_dispatcher.dispatch(event)
        
        # Generate Exotel passthru response
        passthru_response = self._generate_passthru(response)
        
        return {
            "provider": "exotel",
            "call_id": call_sid,
            "passthru": passthru_response
        }
    
    def _generate_passthru(self, event_response: Dict[str, Any]) -> str:
        """Generate Exotel Passthru XML"""
        responses = event_response.get("responses", [{}])
        greeting = responses[0].get("greeting", "") if responses else ""
        
        passthru = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="woman" language="hi-IN">{greeting}</Say>
    <Record maxLength="60" finishOnKey="#"/>
</Response>"""
        return passthru
    
    def send_tts(self, call_id: str, text: str, voice_config: Dict[str, Any]) -> bool:
        """Send TTS using Exotel"""
        print(f"[Exotel] TTS: {text[:50]}...")
        return True
    
    def start_speech_recognition(self, call_id: str, language: str) -> bool:
        """Start Exotel speech recognition"""
        return True
    
    def end_call(self, call_id: str) -> bool:
        """End Exotel call"""
        print(f"[Exotel] Ending call: {call_id}")
        return True
    
    def transfer_call(self, call_id: str, destination: str) -> bool:
        """Transfer call via Exotel"""
        print(f"[Exotel] Transferring call to: {destination}")
        return True


# ============================================================================
# AIRTEL IQ ADAPTER
# ============================================================================

class AirtelIQAdapter(TelephonyAdapter):
    """
    Adapter for Airtel IQ Voice API
    Docs: https://www.airtel.in/business/airtel-iq
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider_name = "Airtel IQ"
        self.app_id = config.get("app_id")
        self.app_secret = config.get("app_secret")
        self.virtual_number = config.get("virtual_number")
    
    def initialize(self) -> bool:
        """Initialize Airtel IQ client"""
        print(f"[Airtel IQ] Initialized with App ID: {self.app_id}")
        return True
    
    def handle_incoming_call(self, call_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle Airtel IQ incoming call webhook"""
        call_uuid = call_data.get("uuid") or call_data.get("call_uuid")
        caller_number = self.normalize_phone_number(call_data.get("from", ""))
        
        # Create call started event
        event = CallStartedEvent(
            call_id=call_uuid,
            caller_number=caller_number,
            user_status=UserStatus.BUSY
        )
        
        # Dispatch to RAFAIL
        response = event_dispatcher.dispatch(event)
        
        return {
            "provider": "airtel_iq",
            "call_id": call_uuid,
            "response": response
        }
    
    def send_tts(self, call_id: str, text: str, voice_config: Dict[str, Any]) -> bool:
        """Send TTS using Airtel IQ"""
        print(f"[Airtel IQ] TTS: {text[:50]}...")
        return True
    
    def start_speech_recognition(self, call_id: str, language: str) -> bool:
        """Start Airtel IQ speech recognition"""
        return True
    
    def end_call(self, call_id: str) -> bool:
        """End Airtel IQ call"""
        print(f"[Airtel IQ] Ending call: {call_id}")
        return True
    
    def transfer_call(self, call_id: str, destination: str) -> bool:
        """Transfer call via Airtel IQ"""
        print(f"[Airtel IQ] Transferring call to: {destination}")
        return True


# ============================================================================
# TELEPHONY ADAPTER FACTORY
# ============================================================================

class TelephonyAdapterFactory:
    """Factory to create appropriate telephony adapter"""
    
    @staticmethod
    def create(provider: str, config: Dict[str, Any]) -> TelephonyAdapter:
        """
        Create telephony adapter based on provider
        
        Args:
            provider: "twilio", "exotel", or "airtel_iq"
            config: Provider-specific configuration
        
        Returns:
            TelephonyAdapter instance
        """
        adapters = {
            "twilio": TwilioAdapter,
            "exotel": ExotelAdapter,
            "airtel_iq": AirtelIQAdapter
        }
        
        adapter_class = adapters.get(provider.lower())
        if not adapter_class:
            raise ValueError(f"Unknown telephony provider: {provider}")
        
        return adapter_class(config)


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

def example_usage():
    """Example of using telephony adapters"""
    
    # Twilio configuration
    twilio_config = {
        "account_sid": "ACxxxxx",
        "auth_token": "your_auth_token",
        "phone_number": "+1234567890"
    }
    
    # Create Twilio adapter
    twilio = TelephonyAdapterFactory.create("twilio", twilio_config)
    twilio.initialize()
    
    # Simulate incoming call webhook
    call_data = {
        "CallSid": "CAxxxxx",
        "From": "+919876543210",
        "To": "+1234567890",
        "CallStatus": "ringing"
    }
    
    response = twilio.handle_incoming_call(call_data)
    print(response)
