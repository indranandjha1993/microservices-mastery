#!/bin/bash
# Deploy script for Kubernetes deployment

set -e

echo "Deploying Microservices to Kubernetes"
echo "====================================="

# Check kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "kubectl is not installed. Please install kubectl first."
    exit 1
fi

# Check current context
CURRENT_CONTEXT=$(kubectl config current-context)
echo "Current Kubernetes context: $CURRENT_CONTEXT"
echo "Make sure you're deploying to the correct cluster!"
read -p "Continue with deployment? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

echo "Creating namespace..."
kubectl apply -f k8s/namespace.yaml

echo "Deploying PostgreSQL..."
kubectl apply -f k8s/postgres/pvc.yaml
kubectl apply -f k8s/postgres/statefulset.yaml
kubectl apply -f k8s/postgres/service.yaml

echo "Deploying Redis..."
kubectl apply -f k8s/redis/deployment.yaml
kubectl apply -f k8s/redis/service.yaml

echo "Deploying Kafka..."
kubectl apply -f k8s/kafka/statefulset.yaml
kubectl apply -f k8s/kafka/service.yaml

echo "Deploying services..."
kubectl apply -f k8s/user-service/deployment.yaml
kubectl apply -f k8s/user-service/service.yaml

kubectl apply -f k8s/product-service/deployment.yaml
kubectl apply -f k8s/product-service/service.yaml

kubectl apply -f k8s/order-service/deployment.yaml
kubectl apply -f k8s/order-service/service.yaml

kubectl apply -f k8s/payment-service/deployment.yaml
kubectl apply -f k8s/payment-service/service.yaml

kubectl apply -f k8s/notification-service/deployment.yaml
kubectl apply -f k8s/notification-service/service.yaml

echo "Deploying Kong Gateway..."
kubectl apply -f k8s/kong/deployment.yaml
kubectl apply -f k8s/kong/service.yaml
kubectl apply -f k8s/kong/kong-config.yaml

echo "Deploying Ingress..."
kubectl apply -f k8s/ingress.yaml

echo ""
echo "Deployment complete!"
echo ""
echo "Monitor deployment:"
echo "  kubectl get pods -n microservices"
echo "  kubectl get svc -n microservices"
echo ""
echo "View logs:"
echo "  kubectl logs -n microservices -f <pod-name>"
