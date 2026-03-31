# Chapter 25: Load Testing & Chaos Engineering

## Overview

This chapter covers performance testing and chaos engineering to ensure system resilience and reliability.

**See capstone implementation**: [chapters/ch25-load-testing-chaos](/../../capstone/chapters/ch25-load-testing-chaos/)

## Load Testing with Locust

### Running Load Tests

```bash
# Install Locust
pip install locust==2.17.0

# Run locustfile
locust -f locustfile.py --host=http://localhost:8000

# Access web interface
# Open http://localhost:8089
```

### Test Scenarios

The locustfile includes:

- **User Registration**: Load test registration endpoint
- **Product Browsing**: Simulate catalog browsing
- **Order Placement**: Test order creation under load
- **Payment Processing**: Stress test payment service
- **Search Operations**: Load test search functionality

### Key Metrics

- Response time (min, max, avg)
- Requests per second (RPS)
- Error rates
- 95th and 99th percentile response times

## Chaos Engineering

### Pod Killer

Randomly terminate service pods to test resilience:

```bash
python chaos/pod_killer.py --namespace=microservices --interval=30
```

Tests:
- Service recovery and restart
- Load balancing failover
- Persistent volume recovery

### Network Delay Injection

Introduce latency to simulate network issues:

```bash
python chaos/network_delay.py --namespace=microservices --delay=500ms
```

Tests:
- Timeout handling
- Retry logic
- Circuit breaker activation

## Test Scenarios

### 1. High Throughput Test

- 100+ concurrent users
- 5-minute duration
- Measures system capacity

### 2. Spike Test

- Rapid ramp-up of users
- Tests auto-scaling and queue management
- Measures recovery time

### 3. Soak Test

- Moderate load over 2+ hours
- Detects memory leaks
- Identifies performance degradation

### 4. Chaos Test

- Run system under normal load
- Inject random pod failures
- Measure recovery time and data consistency

## Expected Results

### Performance Baselines

- **User Service**: 1000+ RPS at p99 < 50ms
- **Product Service**: 2000+ RPS at p99 < 100ms (with cache)
- **Order Service**: 500+ RPS at p99 < 200ms
- **Payment Service**: 200+ RPS at p99 < 300ms

### Resilience Goals

- Service recovery within 30 seconds of pod failure
- 99.9% availability under chaos conditions
- Zero data loss during service restarts
- Graceful degradation under overload

## Best Practices

1. **Test in Production-like Environment**: Use staging environment mimicking production
2. **Gradual Load Increase**: Ramp up gradually to identify breaking points
3. **Monitor During Tests**: Track system metrics and logs in real-time
4. **Document Results**: Record baseline metrics for comparison
5. **Iterate**: Use findings to improve architecture and code
6. **Automate**: Integrate tests into CI/CD pipeline

## Tools & Monitoring

- **Locust**: Load testing
- **Prometheus**: Metrics collection
- **Grafana**: Visualization
- **Jaeger**: Distributed tracing
- **ELK Stack**: Log aggregation
- **kubectl**: Kubernetes operations
