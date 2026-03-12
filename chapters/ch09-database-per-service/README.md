# Chapter 9: Database per Service Pattern

The database-per-service pattern is a key principle in microservices architecture where each service manages its own data storage independently.

## Overview

Benefits:
- **Technology Freedom**: Each service can choose the best database for its needs
- **Data Isolation**: Services maintain data independence
- **Scalability**: Each service can scale its database independently
- **Resilience**: Database issues in one service don't affect others

Challenges:
- **Data Consistency**: Distributed transactions become complex
- **Data Duplication**: Some data may need to be replicated across services
- **Query Complexity**: Joining data across services requires special handling

## Examples Included

### 1. Multiple PostgreSQL Instances
Two separate services with their own PostgreSQL databases demonstrating complete data isolation.

Files:
- `user_service/main.py`: User service with FastAPI and PostgreSQL
- `user_service/models.py`: SQLAlchemy models for users
- `user_service/database.py`: Database connection setup
- `product_service/main.py`: Product service with its own PostgreSQL
- `product_service/models.py`: SQLAlchemy models for products
- `product_service/database.py`: Database connection setup
- `docker-compose.yml`: Two PostgreSQL instances + services

### 2. Cross-Service Data Synchronization
Event-driven approach to keep data in sync across services.

Files:
- `data_sync/event_handler.py`: Handles events to sync data between services

### 3. Database Migrations
Managing schema changes across multiple service databases.

Files:
- `migration/alembic_setup.py`: Alembic migration configuration example

## Key Patterns

- **Eventual Consistency**: Accept that data across services may be temporarily inconsistent
- **Event Sourcing**: Track all changes as events for audit trail
- **CQRS**: Separate read and write models
- **Saga Pattern**: Coordinate transactions across services

## Running the Examples

```bash
# Start databases and services
docker-compose up -d

# Run user service
cd user_service
python main.py

# Run product service in another terminal
cd product_service
python main.py
```

## Further Reading

- Microservices Patterns: Database per Service: https://microservices.io/patterns/data/database-per-service.html
- SQLAlchemy ORM: https://docs.sqlalchemy.org/
- Database Migrations with Alembic: https://alembic.sqlalchemy.org/
