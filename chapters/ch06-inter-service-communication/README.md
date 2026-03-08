# Chapter 6: Inter-Service Communication

## Overview

This chapter demonstrates three primary patterns for microservice communication:

1. **REST/HTTP**: Synchronous, request-response
2. **gRPC**: High-performance RPC, strongly typed
3. **Events/Kafka**: Asynchronous, publish-subscribe

## Architecture

```
┌────────────────────────────────────────────────────────┐
│              Inter-Service Communication                │
├────────────────────────────────────────────────────────┤
│                                                        │
│  REST/HTTP (Synchronous)                             │
│  ├─ User Service ────────> Product Service           │
│  └─ Order Service ────────> User Service             │
│                                                        │
│  gRPC (High Performance)                             │
│  ├─ Order Service ─gRPC──> User Service              │
│  └─ Order Service ─gRPC──> Product Service           │
│                                                        │
│  Kafka Events (Asynchronous)                         │
│  ├─ Order Service ──Event──> Event Bus               │
│  └─ [Inventory, Shipping] consume events             │
│                                                        │
└────────────────────────────────────────────────────────┘
```

## Files

### REST Example
- `rest_example/user_service.py` - REST API server
- `rest_example/order_service.py` - Service calling other services via HTTP

### gRPC Example
- `grpc_example/user.proto` - Protocol Buffer definition
- `grpc_example/user_server.py` - gRPC server implementation
- `grpc_example/user_client.py` - gRPC client implementation

### Event Example
- `event_example/producer.py` - Kafka event producer
- `event_example/consumer.py` - Kafka event consumer
- `event_example/events.py` - Event schemas with Pydantic

### Orchestration
- `docker-compose.yml` - Full stack with Kafka and services

## Pattern Comparison

### REST (HTTP)

**Pros:**
- Simple, widely understood
- Easy debugging (curl, browser)
- Good for public APIs
- Standard HTTP tooling

**Cons:**
- Verbose payloads
- Tight coupling
- Slower performance
- No native streaming

**Use When:**
- External APIs
- Public-facing endpoints
- Simple one-off queries

```python
# REST Example
async with httpx.AsyncClient() as client:
    response = await client.get("http://user-service/users/123")
    user = response.json()
```

### gRPC

**Pros:**
- High performance (binary protocol)
- Strongly typed (Protocol Buffers)
- Streaming support
- Connection pooling
- Less bandwidth

**Cons:**
- Steeper learning curve
- Requires .proto files
- Less human-readable
- Language-specific tooling

**Use When:**
- Internal service-to-service
- High-frequency calls
- Streaming data
- Performance critical

```protobuf
service UserService {
    rpc GetUser (UserId) returns (User);
    rpc ListUsers (Empty) returns (stream User);
}
```

### Kafka Events (Async)

**Pros:**
- Loose coupling
- Scalability
- Reliability (persistence)
- Multi-consumer support
- Audit trail

**Cons:**
- Complexity (ordering, retries)
- Eventual consistency
- Operational overhead
- Debugging difficulty

**Use When:**
- Domain events
- Multi-service workflows
- High-volume data
- Decoupled services

```python
# Producer
await producer.send_and_wait(
    "orders",
    OrderCreated(order_id="123", user_id="456"),
)

# Consumer
async for message in consumer:
    await process_order(message.value)
```

## Running Examples

### Prerequisites
```bash
pip install -r requirements.txt
```

### REST Example
```bash
# Terminal 1: User Service
python rest_example/user_service.py

# Terminal 2: Order Service
python rest_example/order_service.py

# Test
curl http://localhost:8001/orders -X POST -H "Content-Type: application/json" \
  -d '{"user_id": 1, "items": [{"product_id": 1, "quantity": 2}]}'
```

### gRPC Example
```bash
# Terminal 1: User Service
python grpc_example/user_server.py

# Terminal 2: Test Client
python grpc_example/user_client.py
```

### Full Stack with Kafka
```bash
docker-compose up

# Producer
python event_example/producer.py

# Consumer
python event_example/consumer.py
```

## Service Discovery

In microservices, services need to find each other:

### Approaches

1. **Hardcoded URLs** (Development)
   ```python
   USER_SERVICE_URL = "http://localhost:8000"
   ```

2. **DNS** (Kubernetes)
   ```python
   USER_SERVICE_URL = "http://user-service:8000"
   ```

3. **Service Registry** (Consul, Eureka)
   ```python
   user_service = registry.get_service("user-service")
   ```

4. **API Gateway** (Single entry point)
   ```
   Client -> API Gateway -> Services
   ```

## Circuit Breaker Pattern

Prevent cascading failures:

```python
from pybreaker import CircuitBreaker

breaker = CircuitBreaker(fail_max=5, reset_timeout=60)

@breaker
async def call_user_service(user_id: int):
    return await get_user(user_id)
```

## Retry Logic

Handle transient failures:

```python
import asyncio

async def call_with_retry(func, max_retries=3, backoff=1):
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(backoff ** attempt)
```

## Timeout Configuration

Prevent hanging requests:

```python
# REST
async with httpx.AsyncClient(timeout=5.0) as client:
    response = await client.get(url)

# gRPC
response = stub.GetUser(
    request,
    timeout=5.0,
)
```

## Error Handling

Handle service failures gracefully:

```python
try:
    user = await get_user(user_id)
except httpx.TimeoutException:
    logger.error(f"User service timeout for user {user_id}")
    raise ServiceUnavailable()
except httpx.HTTPError as e:
    logger.error(f"User service error: {e}")
    raise ExternalServiceError()
```

## Monitoring Communication

### Metrics to Track
- Request latency
- Error rate
- Throughput
- Circuit breaker state

### Logging
Log all service-to-service calls:

```python
logger.info(
    "Service call",
    extra={
        "source": "order-service",
        "target": "user-service",
        "method": "GetUser",
        "duration_ms": 125,
        "status": "success",
    },
)
```

### Distributed Tracing
Correlate requests across services:

```python
from jaeger_client import Config

# Send request with trace ID
headers = {"X-Trace-ID": trace_id}
response = await client.get(url, headers=headers)
```

## Deployment Considerations

### REST
- Simple load balancing
- Standard reverse proxy (Nginx, HAProxy)
- HTTP/2 for performance

### gRPC
- L7 load balancing required
- Envoy proxy recommended
- Connection-oriented

### Kafka
- Requires broker cluster
- Consumer group management
- Topic replication

## Common Pitfalls

1. **Synchronous All the Way**: Everything becomes blocking
2. **No Timeouts**: Services can hang indefinitely
3. **No Retries**: Transient failures cause failures
4. **No Circuit Breakers**: Cascading failures
5. **Tight Coupling**: Changes in one service break others
6. **No Versioning**: API changes break clients
7. **Ignoring Failure**: Not handling service unavailability
8. **No Monitoring**: Flying blind in production

## Best Practices

1. **Prefer Async for Notifications**: Use events
2. **Use Sync for Queries**: Use REST/gRPC
3. **Implement Timeouts**: Always set timeouts
4. **Implement Retries**: Handle transient failures
5. **Use Circuit Breakers**: Prevent cascading failures
6. **Version APIs**: Support multiple versions
7. **Monitor Communication**: Track all calls
8. **Implement Backpressure**: Handle overload gracefully
9. **Use API Gateway**: Single entry point
10. **Implement Correlation IDs**: Trace requests

## Next Steps

1. Implement service mesh (Istio, Linkerd)
2. Add distributed tracing (Jaeger, Zipkin)
3. Implement API versioning
4. Add rate limiting and throttling
5. Implement authentication (mTLS, JWT)
6. Set up request correlation IDs
7. Implement bulkheads for resilience
8. Add observability (metrics, logs, traces)
