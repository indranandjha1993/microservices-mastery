# Chapter 13: Authentication Across Services

This chapter demonstrates enterprise-grade authentication and authorization patterns for microservices architectures, including JWT-based auth, role-based access control (RBAC), and service-to-service authentication mechanisms.

## Key Concepts

- **JWT Authentication**: Token-based authentication with access and refresh tokens
- **Role-Based Access Control (RBAC)**: Fine-grained authorization based on user roles
- **Gateway-Level Verification**: Centralized JWT validation at API gateway
- **Service-to-Service Auth**: mTLS and API key-based authentication between services
- **Token Refresh**: Safe token rotation and refresh mechanisms

## Components

### Auth Service
- JWT token generation with claims
- User authentication with password hashing (bcrypt)
- Token refresh endpoint
- User model with roles

### Gateway Middleware
- JWT token verification middleware
- Token expiration handling
- Claims extraction and request enrichment

### Service-to-Service Authentication
- mTLS configuration for secure inter-service communication
- API key-based authentication
- Service identity verification

## Running the Examples

### Prerequisites
```bash
pip install fastapi uvicorn pydantic python-jose[cryptography] passlib[bcrypt] httpx pytest
```

### Start the Auth Service
```bash
cd auth_service
python -m uvicorn main:app --reload --port 8001
```

### Run Tests
```bash
pytest tests/test_auth.py -v
```

## Security Best Practices

1. **Token Secrets**: Store JWT secrets in environment variables, never in code
2. **HTTPS Only**: Always use HTTPS in production for token transmission
3. **Token Expiration**: Keep access token TTL short (15-60 minutes)
4. **Refresh Tokens**: Store refresh tokens securely (HttpOnly cookies or secure storage)
5. **Rate Limiting**: Implement rate limiting on auth endpoints to prevent brute force attacks
6. **Password Hashing**: Use bcrypt with appropriate cost factors
7. **Audit Logging**: Log all authentication events for security monitoring

## API Endpoints

### Auth Service
- `POST /auth/login`: Authenticate user and get tokens
- `POST /auth/refresh`: Refresh expired access token
- `POST /auth/logout`: Invalidate refresh token
- `GET /auth/verify`: Verify and decode JWT token
- `POST /users`: Create new user (admin only)

## Example Usage

```python
# Login
response = client.post("/auth/login", json={
    "username": "user@example.com",
    "password": "secure_password"
})
tokens = response.json()
access_token = tokens["access_token"]

# Use access token in requests
headers = {"Authorization": f"Bearer {access_token}"}
response = client.get("/protected-endpoint", headers=headers)

# Refresh token when expired
response = client.post("/auth/refresh", json={
    "refresh_token": tokens["refresh_token"]
})
new_access_token = response.json()["access_token"]
```

## File Structure
```
ch13-auth-across-services/
├── README.md
├── auth_service/
│   ├── main.py
│   ├── jwt_handler.py
│   ├── models.py
│   └── rbac.py
├── gateway_auth/
│   └── middleware.py
├── service_to_service/
│   ├── mtls_config.py
│   └── api_key_auth.py
├── shared/
│   └── token_schemas.py
└── tests/
    └── test_auth.py
```

## References

- RFC 7519: JSON Web Token (JWT)
- OWASP Authentication Cheat Sheet
- RFC 8446: TLS 1.3 (for mTLS)
