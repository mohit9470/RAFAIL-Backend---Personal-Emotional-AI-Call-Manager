# RAFAIL - Personal Emotional AI Call Manager

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

**RAFAIL** is a sophisticated female AI call manager that handles phone calls on your behalf with emotional intelligence, grace, and professionalism. Powered by Cerebras API for ultra-fast reasoning, RAFAIL understands emotions, speaks Hindi/English/Hinglish, and protects your time and privacy.

## ✨ Key Features

### 🧠 **Emotional Intelligence**
- Real-time emotion detection (angry, sad, stressed, happy, urgent, confused)
- Adaptive response strategies based on caller's emotional state
- De-escalation techniques for difficult conversations
- Empathetic and comforting communication

### 🌐 **Multilingual Support**
- **Primary:** Hindi
- **Secondary:** English
- **Adaptive:** Hinglish (when caller uses it)
- Automatic language detection and switching

### 🛡️ **Privacy & Security**
- Never shares user's location, schedule, or personal information
- Detects and rejects spam/sales calls
- Handles sensitive requests with discretion
- Secure call logging with full conversation history

### 📊 **Smart Priority Classification**
- 🔴 **Critical** (family emergencies, urgent deadlines)
- 🟠 **Important** (work matters, scheduled meetings)
- 🟢 **Normal** (general inquiries, updates)
- ⚪ **Low Priority** (spam, promotions)

### 📝 **Comprehensive Call Management**
- Captures caller name, purpose, and message
- Records urgency level and callback preferences
- Confirms information accuracy before ending call
- Generates detailed call summaries with emotion analysis

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Cerebras API key ([Get one here](https://cerebras.ai))

### Installation

1. **Clone or download this project:**
```bash
cd "Call manager"
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure your API key:**
```bash
# Copy the example env file
copy .env.example .env

# Edit .env and add your Cerebras API key
notepad .env
```

Update the `.env` file:
```env
CEREBRAS_API_KEY=your_actual_api_key_here
CEREBRAS_MODEL=llama3.1-8b
USER_NAME=Your Name
USER_PREFERRED_LANGUAGE=hindi
```

### Running RAFAIL

#### Interactive Mode (Recommended for Testing)
```bash
python rafail.py
```

Commands in interactive mode:
- `new` or `call` - Start a new call
- `end` - End current call and generate summary
- Type any message - Send as caller input
- `quit` or `exit` - Exit the program

#### Example Scenarios
```bash
python example_scenarios.py
```

This will run pre-built scenarios demonstrating:
- Angry caller handling
- Confused caller support
- Spam detection
- Urgent family calls
- Happy caller interactions
- Hinglish conversations

## 📖 Usage Examples

### Example 1: Basic Call Flow

```python
from rafail import RAFAIL

# Initialize RAFAIL
rafail = RAFAIL()

# Start a new call
rafail.start_new_call(caller_number="+91-9876543210")

# Handle caller messages
rafail.handle_caller_message("नमस्ते, मुझे उनसे बात करनी है।")
rafail.handle_caller_message("मेरा नाम राहुल है। मीटिंग के बारे में बात करनी थी।")
rafail.handle_caller_message("यह बहुत ज़रूरी है। आज ही बात करनी है।")

# End call and get summary
summary = rafail.end_current_call()
print(summary.to_formatted_string())
```

### Example 2: Handling Emotional Callers

```python
# RAFAIL automatically detects emotions and adapts

# Angry caller
rafail.handle_caller_message("मुझे तुरंत बात करनी है! यह बहुत urgent है!")
# RAFAIL responds: "मैं समझ सकती हूँ कि ये आपके लिए बहुत ज़रूरी है..."

# Confused caller
rafail.handle_caller_message("Actually... I'm not sure... maybe...")
# RAFAIL responds patiently and clarifies
```

## 🏗️ Architecture

```
RAFAIL/
├── rafail.py                 # Main application entry point
├── call_handler.py           # Core call handling logic
├── conversation_manager.py   # Conversation flow & multilingual
├── emotion_detector.py       # Emotion detection system
├── cerebras_engine.py        # Cerebras API integration
├── models.py                 # Data models (Pydantic)
├── config.py                 # Configuration management
├── example_scenarios.py      # Test scenarios
├── requirements.txt          # Python dependencies
└── .env                      # Configuration (create from .env.example)
```

## 🎯 Core Components

### 1. **Call Handler** ([call_handler.py](file:///c:/Users/mohit/OneDrive/Desktop/Call%20manager/call_handler.py))
- Manages complete call lifecycle
- Information extraction and validation
- Security filtering
- Call summary generation

### 2. **Conversation Manager** ([conversation_manager.py](file:///c:/Users/mohit/OneDrive/Desktop/Call%20manager/conversation_manager.py))
- Multilingual conversation flow
- Context-aware responses
- Greeting and closing templates
- Language detection

### 3. **Emotion Detector** ([emotion_detector.py](file:///c:/Users/mohit/OneDrive/Desktop/Call%20manager/emotion_detector.py))
- Real-time emotion analysis
- Adaptive response strategies
- Tone and pace adjustments
- Escalation detection

### 4. **Cerebras Engine** ([cerebras_engine.py](file:///c:/Users/mohit/OneDrive/Desktop/Call%20manager/cerebras_engine.py))
- Ultra-fast AI reasoning
- Emotion classification
- Priority assignment
- Natural language processing

## 📋 Call Summary Format

After each call, RAFAIL generates a detailed summary:

```
📞 Call Summary
==================================================
• Call ID: abc123de
• Timestamp: 2026-01-11 14:30:00
• Caller Name: राहुल वर्मा
• Emotional Tone: Angry (de-escalated to Neutral)
• Call Purpose: Meeting reschedule
• Message: कल की important meeting cancel हो गई है
• Urgency Level: Very Urgent
• Priority: 🟠 Important
• Callback Preference: Today evening
• Language Used: Hindi
• Confidence Level: High
• Call Duration: 45s
==================================================
```

## 🔒 Privacy & Security Features

RAFAIL is designed with privacy-first principles:

✅ **Never Shares:**
- User's current location or address
- Schedule or calendar details
- Personal phone numbers
- Payment or financial information

✅ **Automatically Handles:**
- Spam detection and rejection
- Security-sensitive requests
- Inappropriate caller behavior
- Silent or suspicious calls

✅ **Data Storage:**
- Call logs stored locally in `call_logs/` directory
- No cloud uploads unless configured
- Full conversation history for review
- Emotion analysis for quality improvement

## ⚙️ Configuration Options

Edit [.env](file:///c:/Users/mohit/OneDrive/Desktop/Call%20manager/.env) to customize:

```env
# API Configuration
CEREBRAS_API_KEY=your_key_here
CEREBRAS_MODEL=llama3.1-8b

# Personal Settings
USER_NAME=Your Name
USER_PREFERRED_LANGUAGE=hindi

# Call Settings
MAX_CALL_DURATION_MINUTES=30
AUTO_CLASSIFY_PRIORITY=true
```

## 🧪 Testing

Run the example scenarios to test all features:

```bash
python example_scenarios.py
```

Available test scenarios:
1. **Angry Caller** - Tests de-escalation and empathy
2. **Confused Caller** - Tests patient clarification
3. **Spam Call** - Tests spam detection
4. **Urgent Family** - Tests critical priority classification
5. **Happy Caller** - Tests positive emotion matching
6. **Hinglish Call** - Tests language mixing

## 🛠️ Troubleshooting

### Issue: "CEREBRAS_API_KEY is not set"
**Solution:** Create a `.env` file and add your API key:
```bash
copy .env.example .env
notepad .env
```

### Issue: "Module not found"
**Solution:** Install dependencies:
```bash
pip install -r requirements.txt
```

### Issue: API connection timeout
**Solution:** Check your internet connection and verify API key is valid

### Issue: Hindi text not displaying properly
**Solution:** Ensure your terminal supports UTF-8 encoding:
```bash
# Windows PowerShell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

## 📦 Dependencies

- **requests** - HTTP client for Cerebras API
- **python-dotenv** - Environment configuration
- **pydantic** - Data validation and modeling

## 🎭 RAFAIL Personality

RAFAIL is designed to be:

✨ **Grace over speed** - Takes time to understand, never rushes  
💝 **Empathy over efficiency** - Prioritizes emotional connection  
🕊️ **Calm over control** - Maintains composure in all situations  
🙏 **Respect over authority** - Treats everyone with dignity

RAFAIL never breaks character and always maintains the persona of a professional, emotionally intelligent female assistant.

## 🔮 Future Enhancements

Planned features for future versions:
- [ ] Voice integration (speech-to-text, text-to-speech)
- [ ] Multi-user support
- [ ] Calendar integration
- [ ] Custom priority rules
- [ ] Analytics dashboard
- [ ] Mobile app integration
- [ ] Voice cloning for personalization

## 📄 License

MIT License - Feel free to use and modify for personal or commercial use.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review example scenarios for usage patterns
3. Check call logs for debugging information

## 🙏 Acknowledgments

- **Cerebras** for ultra-fast AI inference
- Built with Python and love for emotional intelligence
- Inspired by the need for better call management solutions

---

**Made with ❤️ for protecting your time and peace of mind**

*"This was handled better than I could have done myself" - RAFAIL's golden rule*
