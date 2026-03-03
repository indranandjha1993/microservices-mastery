# Chapter 2: Monolith First Approach

## Overview

This chapter demonstrates building a well-structured monolithic e-commerce application using FastAPI and SQLAlchemy. The monolith is designed to be clean, maintainable, and ready for future service extraction.

## Architecture

```
app/
├── main.py           # Application entry point
├── models.py         # SQLAlchemy ORM models
├── schemas.py        # Pydantic request/response schemas
├── database.py       # Database configuration
├── routes/
│   ├── users.py      # User management endpoints
│   ├── products.py   # Product management endpoints
│   └── orders.py     # Order management endpoints
```

## Key Concepts

- **Clean Architecture**: Separation of concerns with clear layers
- **Async/Await**: Modern Python async patterns for high concurrency
- **Database**: SQLAlchemy ORM with async support
- **Validation**: Pydantic for request/response validation
- **Error Handling**: Custom exception classes and middleware

## Setup and Running

### Prerequisites
```bash
pip install -r requirements.txt
```

### Run the application
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Access the API
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- API root: http://localhost:8000/

## Database

The application uses SQLite for development. For production:

```bash
# Create tables
python -c "from app.database import create_tables; create_tables()"

# Run migrations with Alembic
alembic init migrations
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

## API Endpoints

### Users
- `GET /users/` - List all users
- `GET /users/{user_id}` - Get specific user
- `POST /users/` - Create user
- `PUT /users/{user_id}` - Update user
- `DELETE /users/{user_id}` - Delete user

### Products
- `GET /products/` - List products with pagination
- `GET /products/{product_id}` - Get product details
- `POST /products/` - Create product
- `PUT /products/{product_id}` - Update product
- `DELETE /products/{product_id}` - Delete product

### Orders
- `GET /orders/` - List user's orders
- `GET /orders/{order_id}` - Get order details
- `POST /orders/` - Create order
- `PUT /orders/{order_id}/status` - Update order status
- `DELETE /orders/{order_id}` - Cancel order

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test
pytest tests/test_users.py::test_create_user
```

## Design Patterns

### 1. Repository Pattern
Encapsulates data access logic in repository classes, making it easy to switch storage backends.

### 2. Dependency Injection
FastAPI's dependency injection system for database sessions and other resources.

### 3. Middleware
Request logging, error handling, and response formatting.

### 4. Schema Separation
Request schemas (Input) and response schemas (Output) for clarity and validation.

## Future Service Extraction

This monolith is designed to be split into services:

1. **User Service**: User accounts, authentication, profiles
2. **Product Service**: Product catalog, inventory, pricing
3. **Order Service**: Order management, cart, checkout

Clear domain boundaries make extraction straightforward.

## Key Files Explained

### `main.py`
- FastAPI application setup
- Middleware configuration
- Route mounting
- Startup/shutdown events

### `models.py`
- SQLAlchemy ORM models
- Database schema definition
- Relationships between entities

### `schemas.py`
- Pydantic models for validation
- Request/response DTOs
- Separate Input/Output schemas

### `database.py`
- SQLAlchemy engine and session setup
- Database URL configuration
- Async session factory

### Route Modules
- Endpoint implementations
- Business logic
- Error handling
- Response formatting

## Production Considerations

1. **Database**: Switch from SQLite to PostgreSQL
2. **Caching**: Add Redis for session and query caching
3. **Authentication**: Implement JWT or OAuth2
4. **Rate Limiting**: Add throttling to prevent abuse
5. **Monitoring**: Structured logging and metrics
6. **Testing**: Comprehensive unit and integration tests
7. **Documentation**: Keep API docs in sync

## Common Pitfalls to Avoid

- Mixing business logic with route handlers
- Tight coupling between domains
- Insufficient error handling
- Not validating input thoroughly
- Missing database indexes
- No pagination on list endpoints
- Hardcoded configuration values
