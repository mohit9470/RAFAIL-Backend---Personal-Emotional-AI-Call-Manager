"""
Multi-Provider AI Engine for RAFAIL
Supports OpenAI, Gemini (via OpenRouter), Cerebras, and custom APIs
Frontend can dynamically configure which provider to use
"""
import os
import json
import requests
from typing import List, Dict, Optional, Any
from enum import Enum


class AIProvider(Enum):
    """Supported AI providers"""
    OPENAI = "OpenAI"
    GEMINI = "Gemini"
    CEREBRAS = "Cerebras"
    OPENROUTER = "OpenRouter"
    CUSTOM = "Custom"


class MultiProviderAIEngine:
    """
    Unified AI engine that supports multiple providers
    Provider and API key are set dynamically from frontend
    """
    
    def __init__(self):
        # Current configuration (set by frontend)
        self.current_provider: Optional[str] = None
        self.current_api_key: Optional[str] = None
        self.current_model: Optional[str] = None
        self.custom_base_url: Optional[str] = None
        
        # Default models for each provider
        self.default_models = {
            AIProvider.OPENAI.value: "gpt-4-turbo-preview",
            AIProvider.GEMINI.value: "google/gemini-pro",
            AIProvider.CEREBRAS.value: "llama-3.3-70b",
            AIProvider.OPENROUTER.value: "google/gemini-pro",
            AIProvider.CUSTOM.value: ""
        }
        
        # Base URLs for each provider
        self.base_urls = {
            AIProvider.OPENAI.value: "https://api.openai.com/v1/",
            AIProvider.GEMINI.value: "https://openrouter.ai/api/v1/",
            AIProvider.CEREBRAS.value: "https://api.cerebras.ai/v1/",
            AIProvider.OPENROUTER.value: "https://openrouter.ai/api/v1/",
            AIProvider.CUSTOM.value: ""
        }
    
    def configure(
        self, 
        provider: str, 
        api_key: str, 
        model: Optional[str] = None,
        custom_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Configure the AI engine with provider and API key
        Called by frontend via /api/ai/configure endpoint
        
        Args:
            provider: Provider name (OpenAI, Gemini, Cerebras, OpenRouter, Custom)
            api_key: API key for the provider
            model: Optional model name (uses default if not provided)
            custom_url: Custom base URL (only for Custom provider)
        
        Returns:
            Configuration status
        """
        self.current_provider = provider
        self.current_api_key = api_key
        self.current_model = model or self.default_models.get(provider, "")
        self.custom_base_url = custom_url
        
        return {
            "status": "success",
            "message": f"AI engine configured for {provider}",
            "provider": provider,
            "model": self.current_model
        }
    
    def get_current_config(self) -> Dict[str, Any]:
        """Get current configuration"""
        return {
            "provider": self.current_provider,
            "model": self.current_model,
            "is_configured": self.is_configured()
        }
    
    def is_configured(self) -> bool:
        """Check if AI engine is properly configured"""
        return (
            self.current_provider is not None and
            self.current_api_key is not None and
            len(self.current_api_key) > 0
        )
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> Optional[str]:
        """
        Generate AI response using configured provider
        
        Args:
            messages: List of conversation messages [{"role": "user", "content": "..."}]
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated response text or None on error
        """
        if not self.is_configured():
            print("[AI Engine] Error: Not configured. Call /api/ai/configure first")
            return None
        
        try:
            if self.current_provider == AIProvider.OPENAI.value:
                return self._call_openai(messages, temperature, max_tokens)
            
            elif self.current_provider == AIProvider.GEMINI.value:
                return self._call_openrouter(messages, temperature, max_tokens)
            
            elif self.current_provider == AIProvider.CEREBRAS.value:
                return self._call_cerebras(messages, temperature, max_tokens)
            
            elif self.current_provider == AIProvider.OPENROUTER.value:
                return self._call_openrouter(messages, temperature, max_tokens)
            
            elif self.current_provider == AIProvider.CUSTOM.value:
                return self._call_custom(messages, temperature, max_tokens)
            
            else:
                print(f"[AI Engine] Error: Unknown provider '{self.current_provider}'")
                return None
                
        except Exception as e:
            print(f"[AI Engine] Error generating response: {e}")
            return None
    
    def _call_openai(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Optional[str]:
        """Call OpenAI API"""
        url = f"{self.base_urls[AIProvider.OPENAI.value]}chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.current_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.current_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            print(f"[OpenAI] Error {response.status_code}: {response.text}")
            return None
    
    def _call_cerebras(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Optional[str]:
        """Call Cerebras API"""
        url = f"{self.base_urls[AIProvider.CEREBRAS.value]}chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.current_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.current_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            print(f"[Cerebras] Error {response.status_code}: {response.text}")
            return None
    
    def _call_openrouter(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Optional[str]:
        """Call OpenRouter API (supports Gemini and other models)"""
        url = f"{self.base_urls[AIProvider.OPENROUTER.value]}chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.current_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://rafail.app",
            "X-Title": "RAFAIL Assistant"
        }
        
        payload = {
            "model": self.current_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            print(f"[OpenRouter] Error {response.status_code}: {response.text}")
            return None
    
    def _call_custom(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int
    ) -> Optional[str]:
        """Call custom API endpoint"""
        if not self.custom_base_url:
            print("[Custom API] Error: No custom URL configured")
            return None
        
        url = f"{self.custom_base_url}chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.current_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.current_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            print(f"[Custom API] Error {response.status_code}: {response.text}")
            return None
    
    # ========================================================================
    # HIGH-LEVEL AI FUNCTIONS
    # ========================================================================
    
    def analyze_emotion(self, user_input: str, context: str = "") -> Dict[str, Any]:
        """
        Analyze emotion from user input
        
        Args:
            user_input: The caller's message
            context: Additional context
        
        Returns:
            Dictionary with emotion analysis
        """
        system_prompt = """You are an emotion detection expert. Analyze the caller's message and detect their emotional state.

Classify into one of these emotions: angry, sad, stressed, happy, urgent, confused, neutral

Provide your analysis in this exact JSON format:
{
    "emotion": "emotion_name",
    "confidence": 0.85,
    "indicators": ["indicator1", "indicator2"],
    "response_strategy": "strategy description"
}"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context: {context}\n\nCaller message: {user_input}\n\nAnalyze the emotion:"}
        ]
        
        response = self.generate_response(messages, temperature=0.3, max_tokens=300)
        
        if response:
            try:
                # Try to extract JSON from the response
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Fallback
        return {
            "emotion": "neutral",
            "confidence": 0.5,
            "indicators": ["Unable to analyze"],
            "response_strategy": "Proceed with calm and professional tone"
        }
    
    def classify_priority(
        self,
        call_purpose: str,
        urgency: str,
        caller_relationship: str = "unknown"
    ) -> str:
        """
        Classify call priority
        
        Args:
            call_purpose: The purpose of the call
            urgency: Urgency level
            caller_relationship: Relationship to user
        
        Returns:
            Priority classification string
        """
        system_prompt = """You are a priority classification expert. Classify the call into one of these priorities:

- 🔴 Critical (family emergencies, urgent work deadlines, health issues)
- 🟠 Important (work matters, scheduled meetings, important updates)
- 🟢 Normal (general inquiries, casual updates, routine matters)
- ⚪ Low priority (spam, promotions, sales calls)

Respond with ONLY the priority emoji and text (e.g., "🔴 Critical")"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Call Purpose: {call_purpose}\nUrgency: {urgency}\nRelationship: {caller_relationship}\n\nClassify priority:"}
        ]
        
        response = self.generate_response(messages, temperature=0.2, max_tokens=50)
        
        if response:
            response = response.strip()
            if "🔴" in response or "Critical" in response:
                return "🔴 Critical"
            elif "🟠" in response or "Important" in response:
                return "🟠 Important"
            elif "⚪" in response or "Low" in response:
                return "⚪ Low priority"
            else:
                return "🟢 Normal"
        
        return "🟢 Normal"
    
    def generate_call_summary(
        self,
        transcription: str,
        caller_name: Optional[str],
        emotion: str
    ) -> str:
        """
        Generate concise call summary
        
        Args:
            transcription: Full call transcription
            caller_name: Caller's name
            emotion: Detected emotion
        
        Returns:
            Summary string
        """
        system_prompt = "You are a call summarizer. Create concise, one-sentence summaries."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Summarize this call:\nCaller: {caller_name or 'Unknown'}\nEmotion: {emotion}\n\nTranscription: {transcription}"}
        ]
        
        response = self.generate_response(messages, temperature=0.5, max_tokens=100)
        
        return response or "Call summary unavailable"


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

# Create global AI engine instance
ai_engine = MultiProviderAIEngine()
