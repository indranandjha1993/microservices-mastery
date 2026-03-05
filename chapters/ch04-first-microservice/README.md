# Chapter 4: Building Your First Microservice

## Overview

This chapter demonstrates how to build a production-ready microservice with proper structure, error handling, middleware, and testing.

## Architecture

A complete User Service microservice showing:
- Clean separation of concerns
- Structured logging and request tracing
- Error handling and custom exceptions
- Repository pattern for data access
- Comprehensive configuration management
- Middleware for cross-cutting concerns
- Unit and integration tests

## Project Structure

```
app/
├── main.py              # FastAPI application setup
├── config.py            # Configuration management
├── models.py            # SQLAlchemy ORM models
├── schemas.py           # Pydantic request/response schemas
├── repository.py        # Repository pattern
├── middleware.py        # Request/response middleware
├── exceptions.py        # Custom exception classes
└── routes/
    └── users.py         # User endpoints

tests/
└── test_api.py          # Comprehensive API tests

requirements.txt         # Python dependencies
Dockerfile              # Production-ready Docker image
```

## Key Features

### 1. Configuration Management
Using Pydantic Settings for environment-based configuration:
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    debug: bool = False
    log_level: str = "INFO"
```

### 2. Middleware
- Request ID tracking for distributed tracing
- Request/response logging
- Error handling
- CORS support

### 3. Error Handling
Custom exception classes that map to HTTP status codes:
```python
class UserNotFound(ServiceException):
    status_code = 404
    message = "User not found"
```

### 4. Repository Pattern
Abstracts database access:
```python
class UserRepository:
    async def get_by_id(self, user_id: int) -> Optional[User]:
        pass
```

### 5. Testing
Comprehensive test suite using pytest:
```bash
pytest tests/
pytest --cov=app  # With coverage
```

## Setup and Running

### Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn app.main:app --reload --port 8000

# Run tests
pytest -v

# Run with coverage
pytest --cov=app --cov-report=html
```

### Production

```bash
# Build Docker image
docker build -t user-service:latest .

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql://user:password@db:5432/users" \
  user-service:latest

# Run with docker-compose
docker-compose up
```

## API Endpoints

### User Management
- `GET /api/v1/users/` - List users (paginated)
- `GET /api/v1/users/{user_id}` - Get user details
- `POST /api/v1/users/` - Create user
- `PUT /api/v1/users/{user_id}` - Update user
- `DELETE /api/v1/users/{user_id}` - Delete user

### Health Checks
- `GET /health` - Basic health check
- `GET /ready` - Readiness probe (Kubernetes)

## Configuration

Configure via environment variables:

```bash
# Database
DATABASE_URL=sqlite+aiosqlite:///./users.db

# Logging
LOG_LEVEL=INFO

# Service
SERVICE_NAME=user-service
SERVICE_VERSION=1.0.0

# Features
DEBUG=false
```

## Structured Logging

All logs are structured for easy parsing:

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "service": "user-service",
  "request_id": "req-123abc",
  "message": "User created",
  "user_id": "usr-456def",
  "duration_ms": 125
}
```

## Error Responses

Consistent error response format:

```json
{
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "User with ID 123 not found",
    "status_code": 404,
    "request_id": "req-123abc"
  }
}
```

## Testing Strategy

### Unit Tests
Test business logic and repository in isolation

### Integration Tests
Test API endpoints with in-memory database

### Test Database
Uses SQLite in-memory for fast test execution

```python
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
```

## Performance Considerations

1. **Database Connection Pooling**: Configured for concurrent connections
2. **Async/Await**: All I/O operations are non-blocking
3. **Request Validation**: Input validation before database operations
4. **Error Handling**: Fast failure paths without unnecessary processing
5. **Pagination**: Limit result sets to prevent memory issues

## Security Considerations

1. **Input Validation**: Pydantic schemas validate all inputs
2. **CORS**: Configured for trusted origins only
3. **Error Messages**: Don't leak sensitive information
4. **Database Queries**: Use parameterized queries to prevent injection
5. **Logging**: Never log sensitive data (passwords, tokens)

## Monitoring & Observability

### Metrics to Track
- Request count and latency
- Error rate by endpoint and type
- Database query performance
- Service startup/shutdown events

### Logging
All requests are logged with:
- Request ID for tracing
- Method, path, status code
- Response time
- Errors with full stack traces

### Health Checks
- `/health` - Always responds if service is running
- `/ready` - Checks database connectivity

## Deployment

### Kubernetes Manifest
```yaml
apiVersion: v1
kind: Service
metadata:
  name: user-service
spec:
  selector:
    app: user-service
  ports:
    - port: 8000
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: user-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: user-service
  template:
    metadata:
      labels:
        app: user-service
    spec:
      containers:
      - name: user-service
        image: user-service:latest
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
```

## Next Steps

1. Add authentication (JWT/OAuth)
2. Implement service-to-service communication
3. Add caching layer (Redis)
4. Set up distributed tracing (Jaeger)
5. Implement event publishing (Kafka/RabbitMQ)
