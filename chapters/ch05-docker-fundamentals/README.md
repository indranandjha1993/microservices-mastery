# Chapter 5: Docker Fundamentals for Microservices

## Overview

This chapter demonstrates Docker and Docker Compose usage for containerizing and orchestrating microservices. You'll learn multi-stage builds, development vs production setups, and service coordination.

## Key Concepts

- **Docker**: Containerization for consistent environments
- **Multi-Stage Builds**: Optimize image size and build time
- **Docker Compose**: Orchestrate multiple services locally
- **Development Workflow**: Hot-reload for rapid iteration
- **Production Configuration**: Minimal images, non-root users, health checks

## Files

### Dockerfiles
- `Dockerfile.dev` - Development image with auto-reload
- `Dockerfile.prod` - Production multi-stage build

### Docker Compose
- `docker-compose.yml` - Production configuration
- `docker-compose.dev.yml` - Development overrides

### Application
- `app/main.py` - FastAPI app with database and Redis integration
- `app/health.py` - Health check implementation
- `scripts/wait-for-it.sh` - Service dependency waiting script

### Configuration
- `.dockerignore` - Files to exclude from Docker context
- `Makefile` - Common Docker commands

## Running Examples

### Development with Hot Reload

```bash
# Start services with auto-reload
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Access the application
curl http://localhost:8000/health
```

### Production Setup

```bash
# Build images
docker-compose build

# Start services
docker-compose up

# View logs
docker-compose logs -f app
```

### Using Makefile

```bash
# Build development image
make build-dev

# Build production image
make build-prod

# Start development environment
make up-dev

# Stop all services
make down

# View logs
make logs

# Shell into running container
make shell
```

## Architecture

```
┌─────────────────────────────────────────┐
│         Docker Network                  │
├─────────────────────────────────────────┤
│                                         │
│  ┌──────────────┐  ┌──────────────┐   │
│  │  FastAPI     │  │  PostgreSQL  │   │
│  │  (app)       │  │              │   │
│  │  Port 8000   │  │  Port 5432   │   │
│  └──────────────┘  └──────────────┘   │
│                                         │
│  ┌──────────────┐                      │
│  │  Redis       │                      │
│  │  Port 6379   │                      │
│  └──────────────┘                      │
│                                         │
└─────────────────────────────────────────┘
```

## Configuration Details

### Development (`docker-compose.dev.yml`)

```yaml
services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.dev
    volumes:
      - .:/app  # Hot reload
    environment:
      - DEBUG=true
      - DATABASE_URL=postgresql://user:password@postgres:5432/mydb
      - REDIS_URL=redis://redis:6379
```

### Production (`docker-compose.yml`)

```yaml
services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.prod
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 3s
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
```

## Service Dependencies

### Waiting for Dependencies

The `scripts/wait-for-it.sh` script ensures services start in correct order:

```bash
wait-for-it.sh postgres:5432 -- python app/main.py
```

### Health Checks

Services include health checks for orchestration:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 3s
  retries: 3
  start_period: 40s
```

## Docker Image Optimization

### Multi-Stage Build

Separates build dependencies from runtime:

```Dockerfile
# Stage 1: Build
FROM python:3.11-slim as builder
RUN pip install --user -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim
COPY --from=builder /root/.local /home/appuser/.local
```

Benefits:
- Smaller final image (removes compiler, build tools)
- Faster deployments
- Reduced security surface

### Image Size Comparison

```
Development: 800 MB (with hot reload support)
Production:  150 MB (multi-stage optimized)
```

## Best Practices

### 1. Use Non-Root User
```Dockerfile
RUN useradd -m -u 1000 appuser
USER appuser
```

### 2. Health Checks
```Dockerfile
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -f http://localhost:8000/health
```

### 3. Environment Variables
```Dockerfile
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
```

### 4. Minimal Base Images
Use `python:3.11-slim` instead of full `python:3.11`

### 5. Layer Caching
Order Dockerfile commands by change frequency:

```Dockerfile
# Rarely changes (caches well)
COPY requirements.txt .
RUN pip install -r requirements.txt

# Frequently changes (rebuilds often)
COPY . .
```

## Networking

### Service Communication

Services communicate via Docker network:

```python
# Inside container
DATABASE_URL = "postgresql://user:pass@postgres:5432/db"
REDIS_URL = "redis://redis:6379"
```

### Port Mapping

```yaml
ports:
  - "8000:8000"  # host:container
```

## Volume Management

### Development (Bind Mount)
```yaml
volumes:
  - .:/app  # Hot reload
```

### Data Persistence
```yaml
volumes:
  - postgres_data:/var/lib/postgresql/data
```

## Secrets Management

Development:
```bash
# Use .env file
DATABASE_PASSWORD=dev_password
```

Production:
```bash
# Use Docker Secrets or environment variables
docker run --secret db_password myapp
```

## Common Commands

```bash
# Build images
docker-compose build

# Start services
docker-compose up

# Start in background
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f app

# Execute command in running container
docker-compose exec app bash

# View running services
docker-compose ps

# Remove volumes
docker-compose down -v
```

## Troubleshooting

### Service Won't Start
```bash
docker-compose logs app
docker-compose ps
```

### Database Connection Issues
```bash
# Wait for database to be ready
docker-compose exec app psql -h postgres -U user -d mydb -c "\dt"
```

### Port Already in Use
```bash
# Use different port
docker-compose -f docker-compose.yml up -p 8001:8000
```

## Next Steps

1. Push images to Docker Registry (Docker Hub, ECR, GCR)
2. Deploy with Kubernetes
3. Implement CI/CD pipeline (GitHub Actions, GitLab CI)
4. Set up container scanning and security
5. Configure log aggregation (ELK, Loki)
