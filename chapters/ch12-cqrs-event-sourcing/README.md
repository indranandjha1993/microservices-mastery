# Chapter 12: CQRS and Event Sourcing

CQRS (Command Query Responsibility Segregation) and Event Sourcing are advanced patterns
that separate write and read models and store all state changes as events.

## Overview

### CQRS
- **Command Side**: Write operations, business logic
- **Query Side**: Read operations, optimized for queries
- **Event Bus**: Connects command and query sides

### Event Sourcing
- Store all state changes as immutable events
- Derive current state by replaying events
- Complete audit trail
- Time travel capability

## Examples Included

### 1. Commands and Handlers
Command-side write operations.

Files:
- `commands/command_handler.py`: Command processing
- `commands/commands.py`: Command definitions

### 2. Queries and Read Models
Query-side with denormalized data.

Files:
- `queries/query_handler.py`: Query processing
- `queries/read_models.py`: Denormalized read data

### 3. Event Sourcing
Persistent event store and aggregates.

Files:
- `event_sourcing/event_store.py`: Event storage
- `event_sourcing/aggregate.py`: Aggregate base class
- `event_sourcing/order_aggregate.py`: Order aggregate
- `event_sourcing/projections.py`: Event projections

## Key Concepts

- **Command**: Request to change state
- **Event**: Immutable fact that happened
- **Aggregate**: Root entity for consistency
- **Projection**: Denormalized read view
- **Event Stream**: Sequential events for aggregate

## Running the Examples

```bash
# Command and query example
python -c "from commands.command_handler import *; from queries.query_handler import *"

# Event sourcing example
python -c "from event_sourcing.order_aggregate import *"

# Run tests
python -m pytest
```

## Further Reading

- CQRS Pattern: https://martinfowler.com/bliki/CQRS.html
- Event Sourcing: https://martinfowler.com/eaaDev/EventSourcing.html
- Greg Young on CQRS: https://www.youtube.com/watch?v=JHGkaShoyNs
