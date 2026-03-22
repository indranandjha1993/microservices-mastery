# Chapter 16: Kubernetes Orchestration

This chapter covers deploying and managing microservices on Kubernetes with best practices for scalability, reliability, and observability.

## Key Concepts

- **Deployments**: Rolling updates and pod management
- **Services**: Service discovery and load balancing
- **StatefulSets**: Stateful application management
- **ConfigMaps & Secrets**: Configuration management
- **Health Probes**: Liveness and readiness checks
- **Resource Management**: CPU and memory limits/requests
- **Horizontal Pod Autoscaler**: Automatic scaling
- **Ingress**: External access and routing
- **Helm**: Package management for Kubernetes

## Key Files

- `manifests/namespace.yaml`: Namespace isolation
- `manifests/deployment.yaml`: Service deployment with probes
- `manifests/service.yaml`: Service exposure
- `manifests/hpa.yaml`: Horizontal Pod Autoscaler
- `manifests/configmap.yaml`: Configuration
- `manifests/secret.yaml`: Sensitive data
- `manifests/ingress.yaml`: External routing
- `helm/`: Helm chart for package management

## Deployment Best Practices

1. **Health Checks**: Always define liveness and readiness probes
2. **Resource Limits**: Set requests and limits for CPU/memory
3. **Graceful Shutdown**: Implement preStop hooks
4. **Security**: Use RBAC and network policies
5. **Monitoring**: Integrate with observability stack
6. **Helm**: Use Helm for templating and package management
7. **GitOps**: Version control and automated deployment

## Deploying Applications

### Using kubectl
```bash
kubectl apply -f manifests/
kubectl rollout status deployment/user-service -n microservices
```

### Using Helm
```bash
helm install user-service ./helm -n microservices
helm upgrade user-service ./helm -n microservices
helm uninstall user-service -n microservices
```

### Monitoring Deployment
```bash
kubectl get pods -n microservices
kubectl logs deployment/user-service -n microservices
kubectl describe pod <pod-name> -n microservices
```

## File Structure
```
ch16-kubernetes/
├── README.md
├── manifests/
│   ├── namespace.yaml
│   ├── user-service/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   ├── hpa.yaml
│   │   ├── configmap.yaml
│   │   └── secret.yaml
│   ├── postgres/
│   │   ├── statefulset.yaml
│   │   └── pvc.yaml
│   └── ingress.yaml
├── helm/
│   ├── Chart.yaml
│   ├── values.yaml
│   └── templates/
│       ├── deployment.yaml
│       ├── service.yaml
│       ├── configmap.yaml
│       └── ingress.yaml
└── scripts/
    ├── deploy.sh
    └── rollback.sh
```

## References

- Kubernetes Official Documentation
- Kubernetes Best Practices
- Helm Documentation
- CNCF Cloud Native Patterns
