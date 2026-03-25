# Chapter 19: Project Architecture

## Capstone Project Overview

This chapter introduces the capstone e-commerce platform project that spans chapters 19-25. The project demonstrates a production-quality microservices architecture with modern best practices.

## Project Structure

See the **[capstone directory](/../../capstone/)** at the root level for the complete implementation.

### Key Components

- **User Service**: Authentication and user management
- **Product Service**: Product catalog with Redis caching
- **Order Service**: Order orchestration using the saga pattern
- **Payment Service**: Payment processing with Stripe integration
- **Notification Service**: Event-driven notifications via Kafka
- **Kong Gateway**: API gateway for routing and rate limiting
- **Kafka**: Event streaming platform
- **PostgreSQL**: Separate database per microservice
- **Redis**: Distributed caching layer

## Architecture Patterns

- **Database per Service**: Each service has its own PostgreSQL database
- **Event-Driven Architecture**: Services communicate via Kafka events
- **Saga Pattern**: Distributed transactions for order processing
- **API Gateway**: Kong provides unified API interface
- **Circuit Breaker**: Resilience patterns for inter-service calls
- **Caching Strategy**: Redis for product and inventory caching

## Technology Stack

- **Framework**: FastAPI 0.104
- **Database**: PostgreSQL 16 with async SQLAlchemy
- **Message Queue**: Apache Kafka with aiokafka
- **Caching**: Redis 7.2
- **API Gateway**: Kong 3.4
- **Container**: Docker and Docker Compose
- **Orchestration**: Kubernetes manifests included
- **Load Testing**: Locust for performance testing
- **Chaos Engineering**: Pod killer and network delay tools
