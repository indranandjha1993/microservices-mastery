# Microservices Mastery — From Zero to Industrial-Grade

**The complete companion code repository for the Microservices Mastery ebook.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-24+-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-1.28+-326CE5?logo=kubernetes&logoColor=white)](https://kubernetes.io)
[![Kafka](https://img.shields.io/badge/Kafka-3.6+-231F20?logo=apachekafka&logoColor=white)](https://kafka.apache.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?logo=postgresql&logoColor=white)](https://postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7.2+-DC382D?logo=redis&logoColor=white)](https://redis.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Download the Free Ebook (95 Pages)

**[Download Microservices Mastery — Free 95-Page Ebook (PDF)](Microservices_Mastery_Ebook.pdf)**

25 chapters covering everything from "Why Microservices?" to deploying a full e-commerce platform on Kubernetes. Includes 10 architecture diagrams. Written by someone who's built and broken microservices in production for 10+ years.

> Also available on [LinkedIn](https://www.linkedin.com/in/indranandjha1993) — follow me for more backend engineering content.

---

## What's Inside

This repo contains **200+ production-quality files** with working code for every concept in the ebook — not pseudo-code, not snippets, but complete runnable examples.

### Part 1: Foundations (Chapters 1-6)

| Chapter | Topic | Code |
|---------|-------|------|
| 1 | [Why Microservices? — The Honest Truth](chapters/ch01-why-microservices/) | Monolith vs microservice comparison, interactive decision matrix |
| 2 | [Monolith First — Building the Starting Point](chapters/ch02-monolith-first/) | Well-structured FastAPI monolith with SQLAlchemy, Pydantic |
| 3 | [Domain-Driven Design — Finding Service Boundaries](chapters/ch03-domain-driven-design/) | Bounded contexts, value objects, aggregates, domain events |
| 4 | [Your First Microservice — FastAPI from Scratch](chapters/ch04-first-microservice/) | Production-ready service with config, middleware, tests |
| 5 | [Docker Fundamentals — Containerizing Everything](chapters/ch05-docker-fundamentals/) | Multi-stage builds, compose, health checks, Makefile |
| 6 | [Inter-Service Communication — REST, gRPC & Events](chapters/ch06-inter-service-communication/) | REST, gRPC proto/server/client, Kafka producer/consumer |

### Part 2: Core Patterns (Chapters 7-12)

| Chapter | Topic | Code |
|---------|-------|------|
| 7 | [API Gateway — The Front Door](chapters/ch07-api-gateway/) | Kong, Traefik, custom FastAPI gateway with rate limiting |
| 8 | [Service Discovery & Load Balancing](chapters/ch08-service-discovery/) | Consul, Kubernetes DNS, custom registry, client-side LB |
| 9 | [Database Per Service — Data Ownership](chapters/ch09-database-per-service/) | Isolated DBs, event-driven sync, Alembic migrations |
| 10 | [Event-Driven Architecture — Kafka & RabbitMQ](chapters/ch10-event-driven-architecture/) | Producers, consumers, outbox pattern, dead letter queues |
| 11 | [Saga Pattern — Distributed Transactions](chapters/ch11-saga-pattern/) | Orchestrator, choreography, compensation, state machine |
| 12 | [CQRS & Event Sourcing](chapters/ch12-cqrs-event-sourcing/) | Command/query handlers, event store, aggregate replay |

### Part 3: Production Engineering (Chapters 13-18)

| Chapter | Topic | Code |
|---------|-------|------|
| 13 | [Authentication & Authorization Across Services](chapters/ch13-auth-across-services/) | JWT, refresh tokens, RBAC, mTLS, API key auth |
| 14 | [Observability — Logging, Metrics & Tracing](chapters/ch14-observability/) | Structured logging, Prometheus, OpenTelemetry, Grafana |
| 15 | [Resilience — Circuit Breakers, Retries & Bulkheads](chapters/ch15-resilience-patterns/) | Circuit breaker, exponential backoff, bulkhead, fallback |
| 16 | [Kubernetes — Orchestrating Your Services](chapters/ch16-kubernetes/) | Deployments, HPA, ConfigMaps, Secrets, health probes |
| 17 | [CI/CD Pipeline — From Commit to Production](chapters/ch17-cicd-pipeline/) | GitHub Actions CI/CD, Docker build, security scanning |
| 18 | [Testing Microservices — Unit, Integration & Contract](chapters/ch18-testing-microservices/) | Unit, integration, contract tests, Locust load testing |

### Part 4: Capstone — Industrial E-Commerce Platform (Chapters 19-25)

| Chapter | Topic | Code |
|---------|-------|------|
| 19 | [Project Architecture & Service Map](chapters/ch19-project-architecture/) | Architecture, shared events, Kafka utils, docker-compose |
| 20 | [User Service — Auth, Profiles & RBAC](chapters/ch20-user-service/) | JWT auth, registration, login, profile management |
| 21 | [Product & Inventory Service](chapters/ch21-product-inventory-service/) | CRUD, Redis caching, inventory tracking, search |
| 22 | [Order Service — Saga Orchestration](chapters/ch22-order-service/) | Distributed saga, compensation, order state tracking |
| 23 | [Payment & Notification Services](chapters/ch23-payment-notification-services/) | Stripe integration, Kafka consumer, email templates |
| 24 | [Deploying to Kubernetes](chapters/ch24-kubernetes-deployment/) | Full K8s manifests for all services, Ingress, TLS |
| 25 | [Load Testing & Chaos Engineering](chapters/ch25-load-testing-chaos/) | Locust tests, pod killer, network delay injection |

---

## Capstone: E-Commerce Platform

The [capstone/](capstone/) directory contains a **complete microservices e-commerce platform** with 5 services:

```
capstone/
├── services/
│   ├── user-service/          # Port 8001 — JWT auth, profiles
│   ├── product-service/       # Port 8002 — Catalog, Redis cache
│   ├── order-service/         # Port 8003 — Saga orchestration
│   ├── payment-service/       # Port 8004 — Stripe, transactions
│   └── notification-service/  # Port 8005 — Kafka consumer, emails
├── shared/                    # Event schemas, Kafka utils
├── k8s/                       # Kubernetes manifests
├── scripts/                   # Setup, deploy, seed data
└── docker-compose.yml         # Full stack (all services + infra)
```

### Run the Full Platform

```bash
cd capstone
chmod +x scripts/setup.sh
./scripts/setup.sh

# Or manually:
docker-compose up -d

# Seed sample data
python scripts/seed_data.py
```

**Services:**
- http://localhost:8000 — Kong API Gateway
- http://localhost:8001 — User Service
- http://localhost:8002 — Product Service
- http://localhost:8003 — Order Service
- http://localhost:8004 — Payment Service

---

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git

### Run Any Chapter

```bash
# Clone the repo
git clone https://github.com/indranandjha1993/microservices-mastery.git
cd microservices-mastery

# Pick a chapter
cd chapters/ch04-first-microservice
pip install -r requirements.txt
uvicorn app.main:app --reload

# Or run with Docker (chapters 5+)
cd chapters/ch05-docker-fundamentals
docker-compose up
```

### Run Tests

```bash
cd chapters/ch04-first-microservice
pytest -v
pytest --cov=app --cov-report=html
```

---

## Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python 3.11+** | Primary language |
| **FastAPI** | Async web framework |
| **SQLAlchemy 2.0** | Async ORM |
| **Pydantic v2** | Validation & settings |
| **PostgreSQL 16** | Primary databases |
| **Redis 7.2** | Caching & sessions |
| **Apache Kafka** | Event streaming |
| **RabbitMQ** | Message queuing |
| **Docker** | Containerization |
| **Kubernetes** | Orchestration |
| **Kong / Traefik** | API Gateway |
| **Prometheus + Grafana** | Monitoring |
| **OpenTelemetry + Jaeger** | Distributed tracing |
| **Locust** | Load testing |
| **gRPC** | High-performance RPC |
| **Stripe** | Payment processing |

---

## Learning Path

```
Start Here
    │
    ▼
Part 1: Foundations ──────────── Build your first microservice
    │
    ▼
Part 2: Core Patterns ───────── Master the patterns that matter
    │
    ▼
Part 3: Production Engineering ─ Make it production-ready
    │
    ▼
Part 4: Capstone ─────────────── Build a complete platform
```

---

## Author

**Indra Nand Jha**
Senior Backend Engineer | 10+ Years Production Experience

- LinkedIn: [linkedin.com/in/indranandjha1993](https://linkedin.com/in/indranandjha1993) (100K+ followers)
- GitHub: [github.com/indranandjha1993](https://github.com/indranandjha1993)

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

If this helps you, give it a star and share it with someone starting their microservices journey.
