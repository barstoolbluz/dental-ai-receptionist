# Dental AI Receptionist
## Redwood Family Dental & Orthodontics

A 24/7 AI-powered receptionist handling inbound calls and social media DMs for dental practices.

## Features

- **Voice Call Handling** via RingCentral
- **Social Media DM Response** (Instagram, Facebook, WhatsApp)
- **Appointment Scheduling** via NexHealth integration
- **Intelligent Escalation** to human staff when needed
- **Multi-language Support** (English & Spanish)
- **Emergency Triage** with appropriate routing
- **Business Hours Awareness** for both locations

## Quick Start

### 1. Clone and Enter Environment

```bash
git clone <repository>
cd dental-ai-receptionist
flox activate
```

### 2. Set API Credentials

Create a `.env` file or export these environment variables:

```bash
export OPENAI_API_KEY="your-openai-key"
export RINGCENTRAL_CLIENT_ID="your-ringcentral-id"
export RINGCENTRAL_CLIENT_SECRET="your-ringcentral-secret"
export NEXHEALTH_API_KEY="your-nexhealth-key"
export META_PAGE_ACCESS_TOKEN="your-meta-token"
export META_WEBHOOK_VERIFY_TOKEN="dental_webhook_2024"
```

### 3. Start the Service

```bash
# In activated Flox environment
start-server
```

The service will be available at `http://localhost:8080`

## API Endpoints

### Webhooks

- `POST /webhooks/voice` - Handle incoming voice calls
- `POST /webhooks/dm` - Handle social media DMs
- `GET /webhooks/dm` - Meta webhook verification
- `POST /webhooks/scheduler` - Handle appointment updates

### Health & Admin

- `GET /` - Basic health check
- `GET /health` - Detailed service health
- `GET /admin/stats` - Service statistics
- `POST /admin/test-llm` - Test conversation AI

## Sharing the Environment

The beauty of Flox is that this entire environment is reproducible and shareable:

```bash
# Team member setup
git clone <repository>
cd dental-ai-receptionist
flox activate
# Dependencies automatically installed!
start-server
```

No global installs, no version conflicts, no "works on my machine" issues.

## Development

### Check API Connections
```bash
check-apis
```

### Run Tests
```bash
run-tests
```

### View Logs
```bash
tail -f $LOG_DIR/service.log
```

## Deployment Options

### 1. Docker Container
```bash
flox containerize --tag dental-ai:latest
docker run -p 8080:8080 --env-file .env dental-ai:latest
```

### 2. Systemd Service (Linux)
```bash
sudo cp deployment/dental-ai.service /etc/systemd/system/
sudo systemctl enable dental-ai
sudo systemctl start dental-ai
```

### 3. Cloud Deployment
The Flox environment ensures consistent deployment across:
- AWS ECS/Lambda
- Google Cloud Run
- Azure Container Instances
- Any Kubernetes cluster

## Practice Configuration

The system is configured for:
- **San Mateo Location**: Mon-Thu 8am-6pm, Fri 8am-4pm, Sat 9am-1pm
- **Redwood City Location**: Mon-Thu 8am-6pm, Fri 8am-4pm

### Supported Insurance
- Delta Dental PPO
- Cigna DPPO
- MetLife PDP
- Guardian
- Principal

### Appointment Types
- New Patient Exam (60 min)
- Cleaning (45 min)
- Emergency (30 min)
- Fillings (60 min)
- Crown Prep (90 min)
- Ortho Consult (45 min)

## Escalation Rules

The AI automatically escalates to human staff for:
- Severe pain/emergencies
- Clinical questions requiring medical advice
- Billing disputes over $200
- Angry/frustrated patients
- Complex scheduling needs
- Specific provider requests

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   RingCentral   │────▶│                 │────▶│    NexHealth    │
│   Voice Calls   │     │   FastAPI App   │     │   Scheduling    │
└─────────────────┘     │                 │     └─────────────────┘
                        │   - Webhooks    │
┌─────────────────┐     │   - AI Logic    │     ┌─────────────────┐
│  Meta Platforms │────▶│   - Escalation  │────▶│    OpenAI       │
│   IG/FB/WA DMs  │     │   - Database    │     │   GPT-4 Turbo   │
└─────────────────┘     │                 │     └─────────────────┘
                        └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  SQLite DB      │
                        │  - Call logs    │
                        │  - DM logs      │
                        │  - Appointments │
                        └─────────────────┘
```

## Monitoring

The system logs all interactions and provides metrics on:
- Total calls handled
- DMs processed
- Appointments scheduled
- Escalation rate
- Response times

## Support

For issues or questions, contact the development team or check the logs in `$FLOX_ENV_CACHE/logs/`.