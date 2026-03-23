#!/bin/bash

################################################################################
# Kubernetes Deployment Script
#
# This script handles Kubernetes deployments with rolling updates, health checks,
# and automatic rollback on failure. Supports both staging and production environments.
#
# Usage:
#   ./scripts/deploy.sh [OPTIONS]
#
# Options:
#   -e, --env         Environment: staging|production (default: staging)
#   -i, --image       Docker image to deploy (required)
#   -n, --namespace   Kubernetes namespace (default: default)
#   --kubeconfig      Path to kubeconfig file
#   --deployment      Deployment name (default: app-<env>)
#   --container       Container name in deployment (default: app)
#   --timeout         Rollout timeout in seconds (default: 300)
#   --health-path     Health check endpoint (default: /health)
#   --health-timeout  Health check timeout in seconds (default: 300)
#   --max-surge       Max surge for rolling update (default: 1)
#   --max-unavail     Max unavailable for rolling update (default: 0)
#   --no-wait         Skip waiting for rollout (default: false)
#   -v, --verbose     Verbose output
#   -h, --help        Show this help message
#
# Examples:
#   ./scripts/deploy.sh -e staging -i ghcr.io/myapp:sha-abc123
#   ./scripts/deploy.sh -e production -i ghcr.io/myapp:v1.0.0 --timeout 600
#   ./scripts/deploy.sh -e prod -i myapp:latest --no-wait
#
################################################################################

set -euo pipefail

# Color codes for output
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m' # No Color

# Configuration
ENVIRONMENT="staging"
DOCKER_IMAGE=""
NAMESPACE="default"
KUBECONFIG="${KUBECONFIG:-}"
DEPLOYMENT_NAME=""
CONTAINER_NAME="app"
ROLLOUT_TIMEOUT=300
HEALTH_CHECK_PATH="/health"
HEALTH_CHECK_TIMEOUT=300
MAX_SURGE=1
MAX_UNAVAILABLE=0
SKIP_WAIT=false
VERBOSE=false

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

################################################################################
# Logging Functions
################################################################################

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*"
}

log_success() {
    echo -e "${GREEN}[OK]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*"
}

log_debug() {
    if [[ "$VERBOSE" == "true" ]]; then
        echo -e "${BLUE}[DEBUG]${NC} $*"
    fi
}

################################################################################
# Helper Functions
################################################################################

show_help() {
    head -n 45 "$0" | tail -n +3
}

validate_prerequisites() {
    log_info "Validating prerequisites"

    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed"
        exit 1
    fi
    log_debug "kubectl version: $(kubectl version --client --short)"

    # Check kubeconfig
    if [[ -n "$KUBECONFIG" ]] && [[ ! -f "$KUBECONFIG" ]]; then
        log_error "Kubeconfig file not found: $KUBECONFIG"
        exit 1
    fi

    # Test kubectl connection
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        log_error "Check kubeconfig: ${KUBECONFIG:-default location}"
        exit 1
    fi

    log_success "kubectl is available and configured"
}

validate_image() {
    if [[ -z "$DOCKER_IMAGE" ]]; then
        log_error "Docker image is required (use -i or --image)"
        exit 1
    fi

    log_info "Deploying image: $DOCKER_IMAGE"
}

setup_deployment_name() {
    if [[ -z "$DEPLOYMENT_NAME" ]]; then
        DEPLOYMENT_NAME="app-${ENVIRONMENT}"
    fi

    log_info "Target deployment: $DEPLOYMENT_NAME (namespace: $NAMESPACE)"
}

check_deployment_exists() {
    log_info "Checking if deployment exists"

    if ! kubectl get deployment "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" &> /dev/null; then
        log_error "Deployment not found: $DEPLOYMENT_NAME in namespace $NAMESPACE"
        log_error "Available deployments:"
        kubectl get deployments --namespace "$NAMESPACE" --no-headers | sed 's/^/  /'
        exit 1
    fi

    log_success "Deployment found: $DEPLOYMENT_NAME"
}

backup_deployment() {
    local backup_file="/tmp/deployment-backup-${DEPLOYMENT_NAME}-$(date +%s).yaml"

    log_info "Backing up deployment to $backup_file"

    if kubectl get deployment "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        -o yaml > "$backup_file"; then
        log_success "Deployment backup saved: $backup_file"
    else
        log_warn "Failed to backup deployment"
    fi
}

setup_rolling_update_strategy() {
    log_info "Configuring rolling update strategy"
    log_debug "  Max Surge: $MAX_SURGE"
    log_debug "  Max Unavailable: $MAX_UNAVAILABLE"

    kubectl patch deployment "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":'$MAX_SURGE',"maxUnavailable":'$MAX_UNAVAILABLE'}}}}' \
        || log_warn "Failed to set rolling update strategy"
}

deploy_image() {
    log_info "Updating deployment image"

    if kubectl set image deployment/"$DEPLOYMENT_NAME" \
        "$CONTAINER_NAME"="$DOCKER_IMAGE" \
        --namespace "$NAMESPACE" \
        --record; then
        log_success "Image update initiated"
        return 0
    else
        log_error "Failed to update deployment image"
        return 1
    fi
}

wait_for_rollout() {
    if [[ "$SKIP_WAIT" == "true" ]]; then
        log_warn "Skipping rollout wait (--no-wait specified)"
        return 0
    fi

    log_info "Waiting for deployment rollout (timeout: ${ROLLOUT_TIMEOUT}s)"

    if kubectl rollout status deployment/"$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        --timeout="${ROLLOUT_TIMEOUT}s"; then
        log_success "Deployment rollout completed successfully"
        return 0
    else
        log_error "Deployment rollout failed or timed out"
        return 1
    fi
}

wait_for_ready_replicas() {
    log_info "Waiting for all replicas to be ready"

    local start_time
    start_time=$(date +%s)

    while true; do
        local desired
        local ready

        desired=$(kubectl get deployment "$DEPLOYMENT_NAME" \
            --namespace "$NAMESPACE" \
            -o jsonpath='{.spec.replicas}')
        ready=$(kubectl get deployment "$DEPLOYMENT_NAME" \
            --namespace "$NAMESPACE" \
            -o jsonpath='{.status.readyReplicas}')

        log_debug "Replicas - Desired: $desired, Ready: $ready"

        if [[ "$ready" == "$desired" ]] && [[ -n "$ready" ]]; then
            log_success "All replicas are ready ($ready/$desired)"
            return 0
        fi

        local elapsed
        elapsed=$(($(date +%s) - start_time))
        if [[ $elapsed -gt $ROLLOUT_TIMEOUT ]]; then
            log_error "Timeout waiting for replicas to be ready"
            return 1
        fi

        sleep 5
    done
}

get_deployment_endpoint() {
    log_info "Retrieving deployment endpoint"

    local service_ip
    service_ip=$(kubectl get service "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")

    if [[ -z "$service_ip" ]]; then
        service_ip=$(kubectl get service "$DEPLOYMENT_NAME" \
            --namespace "$NAMESPACE" \
            -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || echo "")
    fi

    if [[ -z "$service_ip" ]]; then
        log_warn "Could not determine service endpoint"
        return
    fi

    echo "$service_ip"
}

perform_health_check() {
    local endpoint=$1
    if [[ -z "$endpoint" ]]; then
        log_warn "Skipping health check - no endpoint available"
        return 0
    fi

    log_info "Performing health check on $endpoint:80$HEALTH_CHECK_PATH (timeout: ${HEALTH_CHECK_TIMEOUT}s)"

    local start_time
    start_time=$(date +%s)

    while true; do
        local http_code
        http_code=$(curl -s -o /dev/null -w "%{http_code}" \
            "http://${endpoint}${HEALTH_CHECK_PATH}" 2>/dev/null || echo "000")

        log_debug "Health check response: HTTP $http_code"

        if [[ "$http_code" == "200" ]]; then
            log_success "Health check passed (HTTP 200)"
            return 0
        fi

        local elapsed
        elapsed=$(($(date +%s) - start_time))
        if [[ $elapsed -gt $HEALTH_CHECK_TIMEOUT ]]; then
            log_error "Health check failed after ${HEALTH_CHECK_TIMEOUT}s"
            return 1
        fi

        log_info "Attempt $((elapsed / 10)): HTTP $http_code, retrying in 10s..."
        sleep 10
    done
}

rollback_deployment() {
    log_error "Initiating rollback"

    if kubectl rollout undo deployment/"$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE"; then
        log_warn "Rollback initiated"

        if kubectl rollout status deployment/"$DEPLOYMENT_NAME" \
            --namespace "$NAMESPACE" \
            --timeout="${ROLLOUT_TIMEOUT}s"; then
            log_success "Rollback completed successfully"
            return 0
        else
            log_error "Rollback status check failed"
            return 1
        fi
    else
        log_error "Failed to initiate rollback"
        return 1
    fi
}

get_deployment_info() {
    log_info "Deployment Information:"

    kubectl get deployment "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        -o wide

    log_info "Pod Status:"
    kubectl get pods \
        -l app="$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" \
        -o wide

    log_info "Recent Events:"
    kubectl describe deployment "$DEPLOYMENT_NAME" \
        --namespace "$NAMESPACE" | grep -A 20 "Events:" || true
}

################################################################################
# Main Function
################################################################################

main() {
    log_info "Starting Kubernetes deployment"
    log_info "Environment: $ENVIRONMENT"

    # Validate input
    validate_prerequisites
    validate_image
    setup_deployment_name

    # Check deployment exists
    check_deployment_exists

    # Backup current state
    backup_deployment

    # Configure and deploy
    setup_rolling_update_strategy
    deploy_image || exit 1

    # Wait for rollout
    if ! wait_for_rollout; then
        log_error "Rollout failed, initiating automatic rollback"
        if ! rollback_deployment; then
            log_error "Rollback also failed, manual intervention may be required"
            get_deployment_info
            exit 1
        fi
        exit 1
    fi

    # Wait for replicas
    if ! wait_for_ready_replicas; then
        log_error "Replicas did not become ready, initiating automatic rollback"
        if ! rollback_deployment; then
            log_error "Rollback also failed, manual intervention may be required"
            get_deployment_info
            exit 1
        fi
        exit 1
    fi

    # Perform health checks
    local endpoint
    endpoint=$(get_deployment_endpoint)
    if [[ -n "$endpoint" ]]; then
        if ! perform_health_check "$endpoint"; then
            log_error "Health check failed, initiating automatic rollback"
            if ! rollback_deployment; then
                log_error "Rollback also failed, manual intervention may be required"
                get_deployment_info
                exit 1
            fi
            exit 1
        fi
    fi

    # Final status
    get_deployment_info

    log_success "Deployment completed successfully"
    log_info "Environment: $ENVIRONMENT"
    log_info "Deployment: $DEPLOYMENT_NAME"
    log_info "Image: $DOCKER_IMAGE"
}

################################################################################
# Parse Arguments
################################################################################

while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -i|--image)
            DOCKER_IMAGE="$2"
            shift 2
            ;;
        -n|--namespace)
            NAMESPACE="$2"
            shift 2
            ;;
        --kubeconfig)
            KUBECONFIG="$2"
            shift 2
            ;;
        --deployment)
            DEPLOYMENT_NAME="$2"
            shift 2
            ;;
        --container)
            CONTAINER_NAME="$2"
            shift 2
            ;;
        --timeout)
            ROLLOUT_TIMEOUT="$2"
            shift 2
            ;;
        --health-path)
            HEALTH_CHECK_PATH="$2"
            shift 2
            ;;
        --health-timeout)
            HEALTH_CHECK_TIMEOUT="$2"
            shift 2
            ;;
        --max-surge)
            MAX_SURGE="$2"
            shift 2
            ;;
        --max-unavail)
            MAX_UNAVAILABLE="$2"
            shift 2
            ;;
        --no-wait)
            SKIP_WAIT=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Execute main function
main
