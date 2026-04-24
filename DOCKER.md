# Docker Setup — Crew Disruption Agent

This guide covers building and running the agent in Docker for local development, testing, and production deployment.

## Quick Start

### Prerequisites
- Docker & Docker Compose installed
- Anthropic API key

### 1. Build & Run Locally

```bash
# Set your API key
export ANTHROPIC_API_KEY="sk-ant-your-key-here"

# Build the image
docker build -t crew-disruption-agent .

# Run the Web UI
docker run -p 8000:8000 \
  -e ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  crew-disruption-agent
```

Then open `http://localhost:8000` in your browser.

### 2. Or Use Docker Compose (Recommended)

```bash
# Set your API key in .env
echo 'ANTHROPIC_API_KEY="sk-ant-your-key-here"' > .env

# Start the agent
docker-compose up -d

# View logs
docker-compose logs -f crew-agent

# Stop the agent
docker-compose down
```

## Project Structure in Container

```
/app/
├── crew_disruption_agent/
│   ├── agent.py                 ← Root agent
│   ├── tools/                   ← Tool implementations
│   ├── models/                  ← Data schemas
│   ├── utils/                   ← Helpers
│   ├── data/                    ← Mock data (mounted read-only)
│   ├── logs/                    ← Agent logs (mounted volume)
│   ├── requirements.txt
│   └── .env
```

## Dockerfile Details

- **Base Image:** `python:3.11-slim` (production-ready)
- **Multi-stage Build:** Reduces final image size by ~50%
- **Health Check:** Container monitors agent health
- **Port:** 8000 (ADK Web UI)
- **Environment:** `PYTHONUNBUFFERED=1` for real-time logs

## Common Tasks

### View Image Details
```bash
docker images | grep crew-disruption
docker inspect crew-disruption-agent
```

### Run in Interactive Mode
```bash
docker run -it \
  -e ANTHROPIC_API_KEY="sk-ant-your-key-here" \
  crew-disruption-agent \
  bash
```

### Run Tests in Container
```bash
docker run --rm \
  crew-disruption-agent \
  pytest -v
```

### Deploy to Cloud Run

```bash
# Build and push to Google Artifact Registry
gcloud builds submit --tag gcr.io/your-project/crew-agent

# Deploy to Cloud Run
gcloud run deploy crew-agent \
  --image gcr.io/your-project/crew-agent \
  --platform managed \
  --region us-central1 \
  --set-env-vars ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

### Deploy to GKE

```bash
# Push to container registry
docker tag crew-disruption-agent gcr.io/your-project/crew-agent
docker push gcr.io/your-project/crew-agent

# Create Kubernetes deployment
kubectl create deployment crew-agent \
  --image=gcr.io/your-project/crew-agent \
  --env="ANTHROPIC_API_KEY=sk-ant-your-key-here"

# Expose via service
kubectl expose deployment crew-agent \
  --type=LoadBalancer \
  --port=8000
```

## Troubleshooting

**Container exits immediately:**
```bash
docker logs <container-id>
```

**API key not recognized:**
```bash
# Verify it's set in the container
docker exec <container-id> env | grep ANTHROPIC
```

**Port already in use:**
```bash
docker run -p 8001:8000 crew-disruption-agent
```

## File Sizes

- **Base Image:** ~140 MB
- **With Dependencies:** ~180 MB (after multi-stage optimization)
- **With Code:** ~180 MB

## Networking

- **Local:** `http://localhost:8000`
- **Docker Compose:** `http://crew-agent:8000` (internal)
- **Cloud Run:** `https://crew-agent-xxxxx.run.app`

---

For detailed setup, see [QUICKSTART.md](./crew_disruption_agent/QUICKSTART.md).
