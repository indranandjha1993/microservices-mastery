# Chapter 7: API Gateway Patterns

This chapter explores API Gateway implementations, a critical component for managing and routing requests in a microservices architecture.

## Overview

An API Gateway is a server that sits between clients and microservices, providing:
- **Request Routing**: Direct traffic to the appropriate service
- **Load Balancing**: Distribute traffic across service instances
- **Rate Limiting**: Protect services from overload
- **Authentication & Authorization**: Centralized security
- **Request/Response Transformation**: Adapt protocols and formats
- **Logging & Monitoring**: Track API usage

## Examples Included

### 1. Kong API Gateway
Kong is a production-grade API Gateway based on Nginx. It offers:
- Plugin architecture for extensibility
- Declarative configuration
- Admin API for dynamic updates

Files:
- `kong/docker-compose.yml`: Complete Kong stack with PostgreSQL
- `kong/kong.yml`: Declarative configuration with routes and plugins
- `kong/setup_routes.sh`: Script to configure Kong via Admin API

### 2. Traefik Reverse Proxy
Traefik is a modern, dynamic reverse proxy designed for container orchestration:
- Auto-discovery of services
- Dynamic configuration
- Middleware support

Files:
- `traefik/docker-compose.yml`: Traefik with sample services
- `traefik/traefik.yml`: Static configuration
- `traefik/dynamic.yml`: Dynamic routing rules

### 3. Custom API Gateway (FastAPI)
A minimal but functional custom gateway demonstrating:
- Basic request routing
- Rate limiting middleware
- JWT authentication
- Request logging

Files:
- `custom_gateway/main.py`: Main gateway application
- `custom_gateway/middleware.py`: Reusable middleware components

## Running the Examples

### Kong Setup
```bash
cd kong
docker-compose up -d
# Wait for services to start
sleep 10
chmod +x setup_routes.sh
./setup_routes.sh
```

### Traefik Setup
```bash
cd traefik
docker-compose up -d
```

### Custom Gateway
```bash
cd custom_gateway
pip install fastapi uvicorn pydantic python-jose cryptography httpx
python main.py
```

## Key Concepts

- **Routing**: Matching requests to destinations based on paths, methods, or headers
- **Rate Limiting**: Protecting backend services from overwhelming traffic
- **Circuit Breaking**: Fail fast when downstream services are unavailable
- **Request Transformation**: Modifying headers, authentication, or body content
- **Monitoring**: Collecting metrics and logs for observability

## Further Reading

- Kong Documentation: https://docs.konghq.com/
- Traefik Documentation: https://doc.traefik.io/
- API Gateway Patterns: https://microservices.io/patterns/apigateway.html
