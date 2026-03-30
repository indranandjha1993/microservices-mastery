# Chapter 24: Kubernetes Deployment

## Kubernetes Configuration

Kubernetes manifests for deploying the microservices platform to production.

**See capstone implementation**: [k8s directory](/../../capstone/k8s/)

## Manifests Structure

### Core Infrastructure

- `namespace.yaml`: Create 'microservices' namespace
- `postgres/`: PostgreSQL StatefulSet with persistent volumes
- `redis/`: Redis deployment for caching
- `kafka/`: Kafka StatefulSet for event streaming

### Microservices

- `user-service/`: User service deployment and service
- `product-service/`: Product service deployment and service
- `order-service/`: Order service deployment and service
- `payment-service/`: Payment service deployment and service
- `notification-service/`: Notification service deployment and service

### API Gateway & Ingress

- `kong/`: Kong gateway deployment
- `kong-config.yaml`: Kong route and service configuration
- `ingress.yaml`: Kubernetes ingress for external access

## Deployment Steps

### Prerequisites

```bash
# Install kubectl
# Configure kubeconfig to point to your cluster
kubectl config current-context
```

### Deploy Using Script

```bash
chmod +x capstone/scripts/deploy.sh
./capstone/scripts/deploy.sh
```

### Manual Deployment

```bash
# Create namespace
kubectl apply -f capstone/k8s/namespace.yaml

# Deploy databases and infrastructure
kubectl apply -f capstone/k8s/postgres/
kubectl apply -f capstone/k8s/redis/
kubectl apply -f capstone/k8s/kafka/

# Deploy services
kubectl apply -f capstone/k8s/user-service/
kubectl apply -f capstone/k8s/product-service/
kubectl apply -f capstone/k8s/order-service/
kubectl apply -f capstone/k8s/payment-service/
kubectl apply -f capstone/k8s/notification-service/

# Deploy gateway and ingress
kubectl apply -f capstone/k8s/kong/
kubectl apply -f capstone/k8s/ingress.yaml
```

## Monitoring & Debugging

```bash
# View pods
kubectl get pods -n microservices

# View services
kubectl get svc -n microservices

# View logs
kubectl logs -n microservices <pod-name> -f

# Port forward for local testing
kubectl port-forward -n microservices svc/user-service 8001:8001

# Shell into pod
kubectl exec -it -n microservices <pod-name> -- /bin/bash
```

## Configuration

### Environment Variables

Each deployment includes environment variables for:
- Database connections
- Service URLs
- Kafka bootstrap servers
- API keys and secrets

### Secrets Management

Use Kubernetes Secrets for sensitive data:

```bash
kubectl create secret generic -n microservices \
  db-credentials \
  --from-literal=username=user \
  --from-literal=password=password
```

## Scaling

Scale services using kubectl:

```bash
kubectl scale deployment -n microservices user-service --replicas=3
```

Or edit deployments directly:

```bash
kubectl edit deployment -n microservices user-service
```

## High Availability

- Services deployed with multiple replicas
- PersistentVolumes for data durability
- Service mesh ready (Istio compatible)
- Load balancing via service discovery
