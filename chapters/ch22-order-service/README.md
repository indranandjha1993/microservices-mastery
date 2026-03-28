# Chapter 22: Order Service & Saga Pattern

## Implementation Details

The Order Service orchestrates complex order workflows using the Saga pattern for distributed transactions.

**See capstone implementation**: [services/order-service](/../../capstone/services/order-service/)

### Key Features

- **Order Management**: Create and track orders
- **Saga Orchestration**: Distributed transaction coordination
- **Order Status Tracking**: PENDING → CONFIRMED → PROCESSING → SHIPPED
- **Saga Steps**: Validate order, reserve inventory, process payment, confirm
- **Compensating Transactions**: Rollback on failures (e.g., release inventory)
- **Event Publishing**: OrderPlaced, OrderConfirmed, OrderCancelled events

### Saga Pattern Implementation

The Order Saga coordinates these steps:

1. **Validate Order**: Check order data validity
2. **Reserve Inventory**: Call product service to reserve items
3. **Process Payment**: Call payment service for transaction
4. **Confirm Order**: Update order status to CONFIRMED

On failure, compensating transactions are executed:
- Release reserved inventory on payment failure
- Mark order as FAILED if any step fails

### Files

- `app/main.py`: FastAPI application
- `app/models.py`: Order, OrderItem, OrderSagaStep models
- `app/schemas.py`: Pydantic validation schemas
- `app/repository.py`: Order and saga step repositories
- `app/saga.py`: Saga orchestrator implementation
- `app/routes.py`: REST API endpoints
- `app/events.py`: Kafka event publishing

### API Endpoints

- `POST /api/v1/orders`: Create order (triggers saga)
- `GET /api/v1/orders/{id}`: Get order details
- `GET /api/v1/orders/user/{user_id}`: Get user's orders
- `PUT /api/v1/orders/{id}/status`: Update order status
- `GET /api/v1/orders`: List all orders

### Error Handling

- Service-to-service retries with exponential backoff
- Timeout handling for inter-service calls
- Comprehensive logging for debugging
- Graceful degradation on service failures
