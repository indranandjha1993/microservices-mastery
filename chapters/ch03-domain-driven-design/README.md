# Chapter 3: Domain-Driven Design

## Overview

This chapter demonstrates Domain-Driven Design (DDD) principles applied to microservices. You'll learn about bounded contexts, value objects, aggregates, repositories, and domain events.

## Key Concepts

### Bounded Contexts
- Clear boundaries between different domains
- Each context has its own models and terminology
- Prevents model pollution and increases maintainability

### Value Objects
- Immutable objects defined by their values, not identity
- Examples: Money, Email, Address
- Encapsulate business rules

### Aggregates
- Cluster of domain objects treated as a single unit
- Each aggregate has a root entity
- Controls access to internal objects

### Domain Services
- Business logic that doesn't fit in a single aggregate
- Coordinates between aggregates and external services

### Domain Events
- Immutable records of significant business occurrences
- Used for async communication between services
- Enable event sourcing patterns

### Repository Pattern
- Abstraction for data access
- Hides persistence details from domain logic
- Makes switching storage backends easy

## Architecture

```
bounded_contexts/
├── user_context/
│   ├── models.py           # User aggregate
│   ├── repository.py       # Data access abstraction
│   └── service.py          # Domain service logic
├── order_context/
│   ├── models.py           # Order aggregate
│   ├── events.py           # Domain events
│   └── service.py          # Order domain service
└── shared/
    └── value_objects.py    # Shared value objects
```

## Bounded Contexts in This Example

### User Context
Manages user accounts and profiles. Concepts:
- User aggregate with email and address value objects
- User repository for persistence
- User service for business operations

### Order Context
Manages orders and order fulfillment. Concepts:
- Order aggregate with items
- Domain events (OrderCreated, OrderShipped)
- Order service for order management

### Shared Kernel
Common value objects used across contexts:
- Money: Represents currency amounts
- Email: Validates and encapsulates email logic
- Address: Represents physical addresses

## Files in This Chapter

### `bounded_contexts/user_context/`
- **models.py**: User aggregate and value objects
- **repository.py**: Repository pattern for user persistence
- **service.py**: Domain service for user operations

### `bounded_contexts/order_context/`
- **models.py**: Order aggregate and related concepts
- **events.py**: Domain events (OrderCreated, OrderShipped)
- **service.py**: Order domain service

### `bounded_contexts/shared/`
- **value_objects.py**: Money, Email, Address value objects

### Root Level
- **context_map.py**: Visualization of context relationships and dependencies

## Running Examples

### Test context structure
```bash
python context_map.py
```

This displays:
- Defined bounded contexts
- Value objects
- Domain events
- Inter-context dependencies

### Use as library
```python
from bounded_contexts.user_context.models import User, Email, Address
from bounded_contexts.user_context.service import UserDomainService

# Create value objects
email = Email("user@example.com")
address = Address("123 Main St", "Springfield", "IL", "62701")

# Create aggregate
user = User(
    user_id="123",
    email=email,
    address=address
)

# Use service
service = UserDomainService()
# ... business operations
```

## Design Patterns Demonstrated

### 1. Value Object Pattern
```python
class Email:
    def __init__(self, value: str):
        if not self._is_valid(value):
            raise ValueError("Invalid email")
        self._value = value

    def __eq__(self, other):
        return isinstance(other, Email) and self._value == other._value
```

### 2. Aggregate Pattern
```python
class Order:
    def __init__(self, order_id: str, user_id: str):
        self.order_id = order_id
        self.user_id = user_id
        self.items: List[OrderItem] = []
        self.status = "pending"
        self.events: List[DomainEvent] = []

    def add_item(self, product_id: str, quantity: int, price: Money):
        item = OrderItem(product_id, quantity, price)
        self.items.append(item)
```

### 3. Repository Pattern
```python
class UserRepository:
    async def save(self, user: User) -> None:
        # Persist user to database
        pass

    async def get_by_id(self, user_id: str) -> Optional[User]:
        # Retrieve user from database
        pass
```

### 4. Domain Events
```python
class OrderCreated(DomainEvent):
    def __init__(self, order_id: str, user_id: str):
        super().__init__()
        self.order_id = order_id
        self.user_id = user_id
```

## Transitioning to Microservices

When extracting microservices from a monolith:

1. **Identify bounded contexts** - Each becomes a potential service
2. **Extract shared value objects** - Move to shared library or duplicate
3. **Define service boundaries** - Clear APIs between services
4. **Implement domain events** - For async communication
5. **Set up event bus** - Kafka, RabbitMQ, or event store

## Anti-Patterns to Avoid

1. **Leaky Abstractions**: Repository exposes database queries
2. **Model Pollution**: Mixing multiple contexts in one model
3. **Anemic Domain**: Models with no business logic
4. **Tight Coupling**: Direct dependencies between contexts
5. **Event Proliferation**: Too many events with low semantic value

## Further Reading

- Eric Evans - "Domain-Driven Design" (the blue book)
- Vaughn Vernon - "Implementing Domain-Driven Design"
- Sam Newman - "Building Microservices"
- Chris Richardson - "Microservices Patterns"
