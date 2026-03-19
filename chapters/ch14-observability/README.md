# Chapter 14: Observability

This chapter covers comprehensive observability for microservices including structured logging, metrics collection, distributed tracing, and health monitoring.

## Key Concepts

- **Structured Logging**: JSON-based logging with correlation IDs for request tracing
- **Prometheus Metrics**: Custom metrics for monitoring application behavior
- **OpenTelemetry Tracing**: Distributed tracing across services
- **Grafana Dashboards**: Visualization of metrics and service health
- **Health Checks**: Comprehensive endpoint health verification
- **Alerting Rules**: Prometheus alerting for anomalies

## Components

### Logging
- Structured JSON logging with correlation IDs
- Log levels and filtering
- Request/response logging middleware
- Async log handlers

### Metrics
- Custom Prometheus metrics (counters, gauges, histograms)
- Request duration and count tracking
- Error rate monitoring
- Service-specific business metrics

### Tracing
- OpenTelemetry integration
- Automatic span creation
- Cross-service trace propagation
- Trace sampling

### Health Checks
- Database connectivity checks
- Cache/Redis health
- Dependency service health
- Memory and resource usage

### Dashboards
- Service performance metrics
- Error rates and SLOs
- Request latency percentiles
- Service dependencies

## Running the Examples

### Prerequisites
```bash
pip install fastapi uvicorn pydantic prometheus-client opentelemetry-api opentelemetry-sdk opentelemetry-exporter-jaeger
```

### Start the Full Stack
```bash
docker-compose up -d
```

### Access Services
- Application: http://localhost:8000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000
- Jaeger UI: http://localhost:16686

### Grafana Setup
1. Log in with admin/admin
2. Add Prometheus data source: http://prometheus:9090
3. Import dashboard JSON from dashboards/grafana_dashboard.json

## Observability Best Practices

1. **Structured Logging**: Always log in JSON format with context
2. **Correlation IDs**: Propagate request IDs across services
3. **Metric Naming**: Follow Prometheus naming conventions
4. **Sampling**: Use trace sampling to avoid high overhead
5. **Retention**: Set appropriate log and metric retention policies
6. **Alerting**: Create meaningful alerts with actionable remediation
7. **SLOs**: Define Service Level Objectives and track against them

## Key Metrics to Track

- Request rate (requests per second)
- Request latency (p50, p95, p99)
- Error rate (4xx, 5xx responses)
- Service dependencies (upstream/downstream)
- Resource usage (CPU, memory)
- Cache hit/miss rates
- Database connection pool usage
- Queue depths

## File Structure
```
ch14-observability/
├── README.md
├── logging/
│   ├── structured_logger.py
│   └── log_config.py
├── metrics/
│   ├── prometheus_metrics.py
│   └── middleware.py
├── tracing/
│   ├── opentelemetry_setup.py
│   └── trace_middleware.py
├── health/
│   └── health_check.py
├── dashboards/
│   └── grafana_dashboard.json
├── alerting/
│   └── alert_rules.yml
└── docker-compose.yml
```

## References

- OpenTelemetry Specification
- Prometheus Best Practices
- Google SRE Book on Monitoring Distributed Systems
- Jaeger Distributed Tracing
