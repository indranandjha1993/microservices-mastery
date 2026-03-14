# Chapter 10: Event-Driven Architecture

Event-driven architecture is a pattern where services communicate asynchronously through events, enabling loose coupling and better scalability.

## Overview

Key Benefits:
- **Loose Coupling**: Services don't call each other directly
- **Asynchronous Processing**: Non-blocking communication
- **Scalability**: Easy to add new consumers
- **Resilience**: Failures in one service don't cascade
- **Auditability**: Complete event history

## Examples Included

### 1. Apache Kafka
Distributed event streaming platform for high-throughput, scalable message processing.

Files:
- `kafka/docker-compose.yml`: Kafka + Zookeeper + Kafka UI
- `kafka/producer.py`: Async Kafka producer with aiokafka
- `kafka/consumer.py`: Async Kafka consumer with consumer groups
- `kafka/schemas.py`: Event schemas using Pydantic

### 2. RabbitMQ
Traditional message broker for reliable message delivery.

Files:
- `rabbitmq/docker-compose.yml`: RabbitMQ setup
- `rabbitmq/publisher.py`: RabbitMQ publisher with aio_pika
- `rabbitmq/subscriber.py`: RabbitMQ subscriber

### 3. Event Patterns

Files:
- `patterns/event_store.py`: Event store implementation
- `patterns/outbox_pattern.py`: Transactional outbox pattern
- `patterns/dead_letter.py`: Dead letter queue handler

## Key Concepts

- **Event**: Immutable record of something that happened
- **Producer**: Service that publishes events
- **Consumer**: Service that listens to events
- **Topic/Queue**: Named channel for events
- **Consumer Group**: Multiple consumers sharing work
- **Dead Letter Queue**: Handling failed messages

## Running the Examples

### Kafka Setup
```bash
cd kafka
docker-compose up -d
python producer.py
python consumer.py
```

### RabbitMQ Setup
```bash
cd rabbitmq
docker-compose up -d
python publisher.py
python subscriber.py
```

## Further Reading

- Apache Kafka: https://kafka.apache.org/
- RabbitMQ: https://www.rabbitmq.com/
- Event Sourcing: https://martinfowler.com/eaaDev/EventSourcing.html
