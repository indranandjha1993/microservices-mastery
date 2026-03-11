# Chapter 8: Service Discovery

Service discovery is a mechanism that allows services to find and communicate with each other dynamically without hard-coded IP addresses or hostnames.

## Overview

In a microservices architecture, services are deployed across multiple servers and containers. Service discovery solves the problem of:
- Services registering themselves and their locations
- Other services discovering where to find them
- Handling service instances coming up and going down
- Load balancing requests across instances

## Patterns and Examples

### 1. Consul-based Service Discovery
Consul is a distributed service mesh with integrated service discovery.

Features:
- Service registration and deregistration
- Health checks
- DNS interface
- Key-value store for configuration

Files:
- `consul/docker-compose.yml`: Consul with sample services
- `consul/register_service.py`: Register services with health checks
- `consul/discover_service.py`: Discover services and call them

### 2. Kubernetes Service Discovery
Kubernetes has built-in service discovery via Service resources.

Files:
- `kubernetes/service.yaml`: Kubernetes Service definition
- `kubernetes/deployment.yaml`: Deployment with service discovery

### 3. Custom DNS-based Discovery
A simple in-memory service registry with DNS fallback.

Files:
- `dns_discovery/service_registry.py`: In-memory service registry
- `dns_discovery/load_balancer.py`: Load balancing strategies
- `client_side_lb/client.py`: Client-side load balancing

## Key Concepts

- **Service Registration**: Services announce their existence and location
- **Service Discovery**: Services find other services
- **Health Checking**: Verify that services are available
- **Load Balancing**: Distribute requests across service instances
- **Deregistration**: Remove services when they shut down

## Running the Examples

### Consul Setup
```bash
cd consul
docker-compose up -d
# Register a service
python register_service.py
# Discover and call the service
python discover_service.py
```

### Custom Service Registry
```bash
cd dns_discovery
python -c "from service_registry import ServiceRegistry; sr = ServiceRegistry(); sr.register('user-service', '127.0.0.1:8001'); print(sr.discover('user-service'))"
```

## Further Reading

- Consul Documentation: https://www.consul.io/docs
- Kubernetes Service Discovery: https://kubernetes.io/docs/concepts/services-networking/service/
- Service Discovery Pattern: https://microservices.io/patterns/service-registry.html
