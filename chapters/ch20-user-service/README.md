# Chapter 20: User Service

## Implementation Details

The User Service handles authentication, user registration, and profile management.

**See capstone implementation**: [services/user-service](/../../capstone/services/user-service/)

### Key Features

- **User Registration**: Create new user accounts with email validation
- **JWT Authentication**: Secure token-based authentication
- **Password Security**: Bcrypt hashing with salt
- **User Profile**: CRUD operations for user data
- **Event Publishing**: UserCreated and UserUpdated events to Kafka
- **Role-Based Access**: Admin, User, and Vendor roles

### Files

- `app/main.py`: FastAPI application with lifespan management
- `app/models.py`: SQLAlchemy User and Role models
- `app/schemas.py`: Pydantic validation schemas
- `app/auth.py`: JWT and password utilities
- `app/routes.py`: REST API endpoints
- `app/repository.py`: Data access layer
- `app/events.py`: Kafka event publishing
- `tests/test_api.py`: Unit and integration tests

### API Endpoints

- `POST /api/v1/users/register`: Register new user
- `POST /api/v1/users/login`: Authenticate user
- `GET /api/v1/users/me`: Get current user (requires token)
- `GET /api/v1/users/{id}`: Get user by ID
- `PUT /api/v1/users/{id}`: Update user profile
- `GET /api/v1/users`: List all users

### Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `JWT_SECRET_KEY`: Secret key for token signing
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka broker addresses
