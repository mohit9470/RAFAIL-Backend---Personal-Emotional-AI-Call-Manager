# 🚀 RAFAIL Production Deployment Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     CALLER (Phone)                          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│          TELEPHONY PROVIDER                                 │
│          (Twilio / Exotel / Airtel IQ)                     │
│                                                             │
│  • Voice Gateway                                            │
│  • TTS/STT Engine                                           │
│  • Call Routing                                             │
└────────────────────┬────────────────────────────────────────┘
                     │ Webhooks (HTTPS)
                     ▼
┌─────────────────────────────────────────────────────────────┐
│          RAFAIL WEBHOOK SERVER (webhooks.py)                │
│                                                             │
│  Endpoints:                                                 │
│  • POST /voice/incoming  → Incoming calls                   │
│  • POST /voice/speech    → Live transcription               │
│  • POST /voice/ended     → Call termination                 │
│  • POST /voice/handoff   → Emergency escalation             │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│          EVENT DISPATCHER (events.py)                       │
│                                                             │
│  • CallStartedEvent                                         │
│  • SpeechToTextStreamEvent                                  │
│  • EmotionUpdateEvent                                       │
│  • CollectCallerInfoEvent                                   │
│  • CallSummaryGeneratedEvent                                │
│  • CallEndedEvent                                           │
│  • HandoffRequiredEvent                                     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│          RAFAIL EVENT HANDLER (event_handlers.py)           │
│                                                             │
│  Coordinates:                                               │
│  • Call Handler (AI Brain)                                  │
│  • Emotion Detector                                         │
│  • Voice Modulator                                          │
│  • Context Management                                       │
└─────────┬───────────────────────────────┬───────────────────┘
          │                               │
          ▼                               ▼
┌─────────────────────┐      ┌──────────────────────────────┐
│  CEREBRAS AI        │      │  VOICE PERSONALITY           │
│  (Ultra-fast)       │      │  (TTS Modulation)            │
│                     │      │                              │
│  • Emotion Analysis │      │  • Pitch Adjustment          │
│  • Response Gen     │      │  • Speed Control             │
│  • Priority Class   │      │  • Warmth Tuning             │
│  • Intent Detection │      │  • Natural Pauses            │
└─────────────────────┘      └──────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│          CALL SUMMARY & LOGS                                │
│                                                             │
│  • JSON logs in call_logs/                                  │
│  • User notifications (SMS/Email/Push)                      │
│  • Dashboard updates                                        │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 System Components

### 1. **Event System** (`events.py`)
- Event-driven architecture
- Type-safe with Pydantic models
- Global call context tracking
- Stateless per call (scalable)

### 2. **Event Handlers** (`event_handlers.py`)
- Processes all call events
- Coordinates AI, voice, and telephony
- Manages conversation contexts
- Handles escalations

### 3. **Voice Personality** (`voice_personality.py`)
- Emotion-adaptive TTS
- Voice safety rules
- Natural pause insertion
- Premium PA personality

### 4. **Telephony Adapters** (`telephony_adapter.py`)
- Provider-agnostic interface
- Twilio, Exotel, Airtel IQ support
- Easy to add new providers
- Normalized phone numbers

### 5. **Webhook Server** (`webhooks.py`)
- Flask REST API
- Handles provider webhooks
- Routes to event system
- Emergency handoff endpoint

## 📦 Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

Dependencies:
- `cerebras-cloud-sdk` - Ultra-fast AI inference
- `flask` - Webhook server
- `twilio` - Twilio integration (optional)
- `pydantic` - Data validation
- `python-dotenv` - Environment config

### 2. Configure Environment
```bash
# Copy and edit .env file
copy .env.example .env
```

Update `.env`:
```env
# Cerebras AI
CEREBRAS_API_KEY=csk-96je92h862vcwnd5erc924rrvetwpt3jwmnfky4ctd3yjkyr
CEREBRAS_MODEL=llama-3.3-70b

# User Settings
USER_NAME=Mohit Kumar Singh
USER_TITLE=Sir
USER_PREFERRED_LANGUAGE=hindi

# Telephony Provider (choose one)
TELEPHONY_PROVIDER=twilio

# Twilio (if using)
TWILIO_ACCOUNT_SID=ACxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1234567890

# Exotel (if using)
EXOTEL_API_KEY=your_api_key
EXOTEL_API_TOKEN=your_api_token
EXOTEL_SID=your_sid

# Airtel IQ (if using)
AIRTEL_APP_ID=your_app_id
AIRTEL_APP_SECRET=your_app_secret
```

## 🚀 Deployment Options

### Option 1: Local Development
```bash
# Start webhook server
python webhooks.py
```

Access at: `http://localhost:5000`

Use **ngrok** for testing with real providers:
```bash
ngrok http 5000
```

Update your telephony provider webhooks to:
```
https://your-ngrok-url.ngrok.io/voice/incoming
https://your-ngrok-url.ngrok.io/voice/speech
https://your-ngrok-url.ngrok.io/voice/ended
```

### Option 2: Production Server (Ubuntu/Debian)

#### Step 1: Server Setup
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.10+
sudo apt install python3.10 python3-pip -y

# Install nginx (for reverse proxy)
sudo apt install nginx -y

# Clone your project
cd /opt
git clone <your-repo> rafail
cd rafail
```

#### Step 2: Install Dependencies
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install packages
pip install -r requirements.txt
pip install gunicorn  # Production WSGI server
```

#### Step 3: Configure Systemd Service
Create `/etc/systemd/system/rafail.service`:
```ini
[Unit]
Description=RAFAIL Telephony Webhook Server
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/rafail
Environment="PATH=/opt/rafail/venv/bin"
ExecStart=/opt/rafail/venv/bin/gunicorn --workers 4 --bind 127.0.0.1:5000 --timeout 120 webhooks:app

[Install]
WantedBy=multi-user.target
```

Start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable rafail
sudo systemctl start rafail
sudo systemctl status rafail
```

#### Step 4: Configure Nginx
Create `/etc/nginx/sites-available/rafail`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/rafail /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### Step 5: SSL Certificate (Required for Webhooks)
```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx -y

# Get SSL certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo certbot renew --dry-run
```

### Option 3: Docker Deployment
Create `Dockerfile`:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=webhooks.py
ENV PYTHONUNBUFFERED=1

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "webhooks:app"]
```

Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  rafail:
    build: .
    ports:
      - "5000:5000"
    environment:
      - CEREBRAS_API_KEY=${CEREBRAS_API_KEY}
      - CEREBRAS_MODEL=${CEREBRAS_MODEL}
      - USER_NAME=${USER_NAME}
      - USER_TITLE=${USER_TITLE}
    volumes:
      - ./call_logs:/app/call_logs
    restart: unless-stopped
```

Deploy:
```bash
docker-compose up -d
```

## 🔌 Telephony Provider Setup

### Twilio Configuration
1. Go to Twilio Console → Phone Numbers
2. Select your number
3. Configure Voice & Fax:
   - **A CALL COMES IN**: Webhook → `https://your-domain.com/voice/incoming`
   - **METHOD**: POST
4. Configure Status Callback:
   - **URL**: `https://your-domain.com/voice/status`

### Exotel Configuration
1. Login to Exotel Dashboard
2. Go to App Bazaar → Custom App
3. Set Passthru URL: `https://your-domain.com/voice/incoming`
4. Enable Call Recording (optional)

### Airtel IQ Configuration
1. Login to Airtel IQ Portal
2. Create Voice App
3. Set Webhook URL: `https://your-domain.com/voice/incoming`
4. Configure Speech-to-Text callbacks

## 🧪 Testing

### Test Webhook Server
```bash
# Check health
curl http://localhost:5000/health

# Simulate incoming call
curl -X POST http://localhost:5000/test/call \
  -H "Content-Type: application/json" \
  -d '{"from": "+919876543210"}'
```

### Test Cerebras Connection
```bash
python test_cerebras.py
```

### Test Voice Modulation
```python
from voice_personality import voice_modulator
from events import EmotionState

# Get TTS config for angry caller
config = voice_modulator.get_tts_config(EmotionState.ANGRY)
print(config)
```

## 📊 Monitoring

### Logs
```bash
# System logs
sudo journalctl -u rafail -f

# Call logs
tail -f call_logs/*.json

# Nginx logs
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### Health Checks
```bash
# Automated health check (add to cron)
*/5 * * * * curl -sf http://localhost:5000/health || echo "RAFAIL is down!"
```

## 🔐 Security Checklist

- [ ] SSL/TLS enabled (HTTPS only)
- [ ] Webhook signature verification
- [ ] Rate limiting on endpoints
- [ ] API key in environment variables
- [ ] Firewall configured (only ports 80, 443)
- [ ] Regular security updates
- [ ] Call logs encrypted at rest
- [ ] Backup strategy in place

## 🚨 Emergency Handoff

When RAFAIL detects critical situations:
1. `HandoffRequiredEvent` is triggered
2. User receives immediate SMS/call
3. Call is transferred to user's number
4. Full context logged for review

Configure user's number in `webhooks.py`:
```python
user_number = "+91XXXXXXXXXX"  # Your emergency contact
```

## 📈 Scaling

### Horizontal Scaling
- Run multiple webhook servers behind load balancer
- Use Redis for shared call context
- Database for call history (PostgreSQL/MongoDB)

### Performance Tuning
- Increase gunicorn workers: `--workers 8`
- Enable response caching
- Use CDN for static assets
- Optimize database queries

## 🆘 Troubleshooting

### Issue: Webhooks not receiving calls
✓ Check SSL certificate is valid
✓ Verify webhook URLs in provider dashboard
✓ Check firewall allows inbound HTTPS
✓ Test with curl from external server

### Issue: Slow response times
✓ Check Cerebras API latency
✓ Increase gunicorn timeout
✓ Monitor server resources (CPU/RAM)
✓ Enable async workers

### Issue: Hindi text not displaying
✓ Ensure UTF-8 encoding in logs
✓ Check database charset (utf8mb4)
✓ Verify TTS provider supports Devanagari

---

**Need Help?**
- Check logs first
- Test individual components
- Verify API keys and credentials
- Contact telephony provider support
