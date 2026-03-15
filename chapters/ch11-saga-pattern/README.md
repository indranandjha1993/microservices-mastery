# Chapter 11: Saga Pattern for Distributed Transactions

The Saga pattern is a way to manage distributed transactions across multiple microservices without traditional ACID guarantees.

## Overview

Types of Sagas:
- **Orchestration**: Central coordinator manages the saga
- **Choreography**: Services react to events and trigger each other

Benefits:
- Handles transactions across service boundaries
- Provides compensation logic for failures
- No distributed locking needed

Challenges:
- Complex error handling
- Eventual consistency
- Difficult to debug

## Examples Included

### 1. Orchestrator Pattern
A central saga orchestrator manages the workflow.

Files:
- `orchestrator/saga_orchestrator.py`: Main orchestrator
- `orchestrator/steps.py`: Individual saga steps
- `orchestrator/compensation.py`: Rollback logic

### 2. Choreography Pattern
Services react to events independently.

Files:
- `choreography/order_service.py`: Initiates saga
- `choreography/inventory_service.py`: Reserves stock
- `choreography/payment_service.py`: Processes payment

### 3. Saga State Machine
Models saga as state machine.

Files:
- `models/saga_state.py`: State machine implementation
- `tests/test_saga.py`: Saga tests

## Key Concepts

- **Saga Step**: Individual business operation
- **Compensation**: Rollback/undo operation
- **Saga Instance**: Single saga execution
- **Idempotency**: Safety for retries

## Running the Examples

```bash
# Orchestrator pattern
python orchestrator/saga_orchestrator.py

# Choreography pattern
python choreography/order_service.py

# Run tests
python -m pytest tests/test_saga.py
```

## Further Reading

- Saga Pattern: https://microservices.io/patterns/data/saga.html
- Orchestration vs Choreography: https://www.future-processing.pl/blog/saga-pattern-in-microservices/
