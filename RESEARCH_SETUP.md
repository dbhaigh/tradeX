# Research Workstation Setup Guide

## Overview

This guide provides a clean, reproducible setup for the MNQ strategy research environment.

## Prerequisites

- Docker Desktop (macOS) or WSL2 (Windows)
- Python 3.12 or later (if not using Docker)
- Git (optional, for cloning repo)

## Quick Start (Docker)

### 1. Clone Repository

```bash
git clone https://github.com/dbhaigh/tradeX.git
cd tradeX
```

### 2. Build and Run Container

```bash
docker-compose up --build
```

### 3. Access Dashboard

Open http://localhost:8080 in your browser

### 4. Verify Setup

```bash
docker-compose ps
```

Expected output:
```
mnq_strategy           Up      8080/tcp
```

## Manual Setup (Without Docker)

### 1. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -e ".[dev]"
```

### 3. Configure Environment

```bash
cp .env.example .env
nano .env  # Edit with your configuration
```

### 4. Configure Logging

```bash
mkdir -p logs
nano logs/.gitkeep  # Create empty log files
```

### 5. Verify Installation

```bash
python -c "import mnq_orb; print('MNQ-ORB loaded successfully')"
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| APP_NAME | Application name | mnq-strategy |
| APP_VERSION | Application version | 1.0.0 |
| DEBUG | Enable debug mode | false |
| LOG_LEVEL | Log level | INFO |
| LOG_FILE | Log file path | /app/logs/strategy.log |
| DATA_DIR | Data directory | /app/data |
| EVENT_JOURNAL | Event journal path | /app/data/event_journal.json |
| STATE_JOURNAL | State journal path | /app/data/state_journal.json |
| WEBHOOK_URL | Webhook URL for alerts | (empty) |
| WEBHOOK_SECRET | Webhook secret | (empty) |

## Docker Volumes

The `data` volume persists strategy data across container restarts.

## Common Commands

### Start Container

```bash
docker-compose up -d
```

### Stop Container

```bash
docker-compose down
```

### Rebuild Container

```bash
docker-compose build --no-cache
docker-compose up -d
```

### Access Container Shell

```bash
docker-compose exec mnq_strategy bash
```

### View Logs

```bash
docker-compose logs -f
```

### Cleanup

```bash
docker-compose down -v --rmi all
```

## Development Workflow

1. Make changes to code
2. Run tests: `pytest tests/ -v`
3. Check linting: `ruff check python/`
4. Check formatting: `ruff format --check python/`
5. Check types: `mypy python/mnq_orb/`
6. Commit and push to GitHub
7. CI will run automated tests

## Troubleshooting

### Container Won't Start

```bash
docker-compose ps
```

Check for errors in container logs:

```bash
docker-compose logs mnq_strategy
```

### Port Already in Use

```bash
docker-compose -p mnq_strategy --build up
```

### Data Lost

The `data` volume persists data. If needed, backup and restore:

```bash
docker-compose down -v
docker-compose up -d
```

## Security Notes

- Never commit `.env` or `.env.*` files
- Use environment variables for sensitive data
- Enable DEBUG mode only in development
