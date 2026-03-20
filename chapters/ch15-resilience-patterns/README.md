# Chapter 15: Resilience Patterns

This chapter covers essential resilience patterns for building fault-tolerant microservices that gracefully handle failures and cascading failures across distributed systems.

## Key Concepts

- **Circuit Breaker**: Prevent cascading failures by stopping requests to failing services
- **Retry with Backoff**: Automatically retry transient failures with exponential backoff
- **Bulkhead**: Isolate resources to prevent resource exhaustion
- **Timeout**: Fail fast and prevent resource leaks
- **Fallback**: Provide alternative responses when primary service fails
- **Rate Limiting**: Control request flow to prevent overload

## Patterns Included

### Circuit Breaker
- Three states: Closed, Open, Half-Open
- Configurable thresholds for failure rate and volume
- Automatic recovery with half-open state testing
- Metrics and monitoring

### Retry Strategy
- Exponential backoff with jitter
- Configurable retry attempts
- Selective retry based on error type
- Max backoff duration caps

### Bulkhead Pattern
- Thread pool isolation
- Semaphore-based resource limiting
- Queue depth tracking
- Resource exhaustion prevention

### Timeout
- Request-level timeouts
- Per-operation timeouts
- Graceful timeout handling
- Async-compatible

### Fallback
- Cache-based fallback
- Default response fallback
- Service degradation
- Graceful degradation strategies

### Combined Pattern
- Resilient HTTP client combining all patterns
- Production-ready implementation
- Comprehensive error handling
- Observable with metrics

## Running the Examples

### Prerequisites
```bash
pip install httpx pytest pytest-asyncio tenacity
```

### Run Tests
```bash
pytest tests/test_circuit_breaker.py -v
pytest tests/test_resilient_client.py -v
```

## Usage Example

```python
from combined.resilient_client import ResilientHttpClient

client = ResilientHttpClient(
    circuit_breaker_threshold=5,
    circuit_breaker_timeout=60,
    max_retries=3,
    timeout_seconds=5,
)

try:
    response = await client.get(
        "https://api.example.com/data",
        fallback_value={"cached": True},
    )
except Exception as e:
    logger.error(f"Request failed: {e}")
```

## Best Practices

1. **Circuit Breaker**: Monitor state transitions and metrics
2. **Retries**: Use exponential backoff with jitter to avoid thundering herd
3. **Timeouts**: Set realistic timeouts based on SLA
4. **Bulkhead**: Size pools based on expected concurrency
5. **Fallback**: Cache responses or provide safe defaults
6. **Monitoring**: Track all resilience metrics
7. **Testing**: Chaos engineering to test failure scenarios

## Key Metrics to Track

- Circuit breaker state transitions
- Retry attempt counts
- Timeout occurrences
- Bulkhead queue depths
- Fallback invocations
- Error rates by type
- Resource pool utilization

## File Structure
```
ch15-resilience-patterns/
├── README.md
├── circuit_breaker/
│   ├── circuit_breaker.py
│   └── example.py
├── retry/
│   ├── retry_decorator.py
│   └── example.py
├── bulkhead/
│   ├── thread_pool_bulkhead.py
│   └── semaphore_bulkhead.py
├── timeout/
│   └── timeout_handler.py
├── fallback/
│   └── fallback_handler.py
├── combined/
│   └── resilient_client.py
└── tests/
    ├── test_circuit_breaker.py
    └── test_resilient_client.py
```

## References

- Release It! Design and Deploy Production-Ready Software
- Hystrix - Netflix Resilience Pattern Library
- Resilience4j - Java Library (Python ports available)
- AWS Well-Architected Framework - Resilience
