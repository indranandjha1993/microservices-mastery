# Chapter 18: Testing Microservices

This chapter covers comprehensive testing strategies for microservices including unit, integration, contract, end-to-end, and performance testing.

## Testing Pyramid

```
        /\
       /E2E\
      /------\
     /Contract \
    /----------\
   /Integration\
  /______________\
   /    Unit    \
  /______________\
```

## Key Concepts

- **Unit Tests**: Test individual functions and classes
- **Integration Tests**: Test service components with dependencies
- **Contract Tests**: Verify service-to-service contracts
- **E2E Tests**: Test complete user workflows
- **Performance Tests**: Measure latency and throughput
- **Test Fixtures**: Reusable test data and setup
- **Mocking**: Isolate components for testing
- **Test Coverage**: Measure code coverage targets

## Test Types

### Unit Tests
- Fast, isolated function testing
- Mock external dependencies
- High coverage target: 80%+

### Integration Tests
- Test with real dependencies (databases, caches)
- Verify API endpoints
- Use test databases

### Contract Tests
- Verify service-to-service contracts
- Consumer-driven contracts
- Prevent breaking changes

### E2E Tests
- Test complete workflows
- Real or near-real environments
- Slow but comprehensive

### Performance Tests
- Load testing with Locust
- Latency profiling
- Throughput benchmarking

## Running Tests

### Run All Tests
```bash
pytest tests/ -v
```

### Run with Coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

### Run Integration Tests Only
```bash
pytest tests/integration -v
```

### Load Testing
```bash
locust -f tests/performance/locustfile.py -u 100 -r 10
```

## File Structure
```
ch18-testing-microservices/
├── README.md
├── unit/
│   ├── test_models.py
│   └── test_services.py
├── integration/
│   ├── test_api.py
│   ├── test_repository.py
│   └── conftest.py
├── contract/
│   ├── test_consumer.py
│   └── test_provider.py
├── e2e/
│   └── test_order_flow.py
├── performance/
│   └── locustfile.py
├── fixtures/
│   └── factories.py
├── conftest.py
└── docker-compose.test.yml
```

## Best Practices

1. **Test Isolation**: Each test is independent
2. **Clear Naming**: Test names describe what they test
3. **Arrange-Act-Assert**: Clear test structure
4. **DRY**: Reuse fixtures and factories
5. **Fast Feedback**: Unit tests run quickly
6. **Deterministic**: Tests are not flaky
7. **Coverage**: Target 80%+ coverage
8. **Documentation**: Tests serve as documentation

## Key Metrics

- **Code Coverage**: Target 80%+
- **Test Execution Time**: Unit tests < 1s, Integration < 10s
- **Mutation Score**: Target 75%+
- **Performance Baseline**: Response time < 100ms p95

## References

- Pytest Documentation
- Testing Microservices (O'Reilly)
- Test Driven Development Best Practices
- Locust Load Testing
