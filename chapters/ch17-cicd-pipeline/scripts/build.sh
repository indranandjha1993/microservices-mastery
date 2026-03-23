#!/bin/bash

################################################################################
# Build Script for Docker Images
#
# This script handles Docker image building, tagging, and pushing to registry.
# It uses git SHA for unique identification and semantic versioning for releases.
#
# Usage:
#   ./scripts/build.sh [OPTIONS]
#
# Options:
#   -r, --registry    Docker registry (default: ghcr.io)
#   -u, --username    Registry username (default: $REGISTRY_USERNAME env var)
#   -p, --password    Registry password (default: $REGISTRY_PASSWORD env var)
#   -t, --tag         Additional tag (e.g., "latest", "v1.0.0")
#   -d, --dockerfile  Dockerfile path (default: Dockerfile)
#   -c, --context     Build context (default: .)
#   -h, --help        Show this help message
#
# Examples:
#   ./scripts/build.sh
#   ./scripts/build.sh -r docker.io -u myuser -p mypass
#   ./scripts/build.sh -t latest -t v1.0.0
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
REGISTRY="${REGISTRY:-ghcr.io}"
USERNAME="${REGISTRY_USERNAME:-}"
PASSWORD="${REGISTRY_PASSWORD:-}"
DOCKERFILE="Dockerfile"
BUILD_CONTEXT="."
ADDITIONAL_TAGS=()

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Get git information
GIT_SHA=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
GIT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")
GIT_TAG=$(git describe --tags --exact-match 2>/dev/null || echo "")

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

################################################################################
# Helper Functions
################################################################################

show_help() {
    head -n 32 "$0" | tail -n +3
}

get_image_name() {
    # Extract repository name from git remote or use default
    local remote_url
    remote_url=$(git config --get remote.origin.url 2>/dev/null || echo "")

    if [[ -z "$remote_url" ]]; then
        echo "microservices/app"
        return
    fi

    # Extract repository name (handle both HTTPS and SSH)
    if [[ "$remote_url" =~ ^git@.*:(.*)\.git$ ]]; then
        echo "${BASH_REMATCH[1]}"
    elif [[ "$remote_url" =~ github\.com/(.*)\.git$ ]]; then
        echo "${BASH_REMATCH[1]}"
    else
        echo "microservices/app"
    fi
}

validate_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    if ! docker info &> /dev/null; then
        log_error "Docker daemon is not running"
        exit 1
    fi

    log_success "Docker is available"
}

validate_dockerfile() {
    if [[ ! -f "$DOCKERFILE" ]]; then
        log_error "Dockerfile not found: $DOCKERFILE"
        exit 1
    fi

    log_success "Dockerfile found: $DOCKERFILE"
}

validate_build_context() {
    if [[ ! -d "$BUILD_CONTEXT" ]]; then
        log_error "Build context directory not found: $BUILD_CONTEXT"
        exit 1
    fi

    log_success "Build context valid: $BUILD_CONTEXT"
}

registry_login() {
    if [[ -z "$USERNAME" ]] || [[ -z "$PASSWORD" ]]; then
        log_warn "Registry credentials not provided, skipping login"
        return
    fi

    log_info "Logging in to Docker registry: $REGISTRY"
    echo "$PASSWORD" | docker login -u "$USERNAME" --password-stdin "$REGISTRY" > /dev/null 2>&1 || {
        log_error "Failed to login to registry"
        exit 1
    }
    log_success "Registry login successful"
}

build_image() {
    local image_name=$1
    local tag=$2
    local full_image="${REGISTRY}/${image_name}:${tag}"

    log_info "Building image: $full_image"

    if docker build \
        --file "$DOCKERFILE" \
        --tag "$full_image" \
        --label "build.date=$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
        --label "build.git.sha=$GIT_SHA" \
        --label "build.git.branch=$GIT_BRANCH" \
        --label "build.git.tag=$GIT_TAG" \
        --label "build.commit=$(git rev-parse --long HEAD 2>/dev/null || echo 'unknown')" \
        --label "build.author=$(git config user.name 2>/dev/null || echo 'unknown')" \
        "$BUILD_CONTEXT"; then
        log_success "Image built successfully: $full_image"
        echo "$full_image"
        return 0
    else
        log_error "Failed to build image: $full_image"
        return 1
    fi
}

push_image() {
    local full_image=$1

    log_info "Pushing image to registry: $full_image"

    if docker push "$full_image"; then
        log_success "Image pushed successfully: $full_image"

        # Get and log image digest
        local digest
        digest=$(docker inspect --format='{{.RepoDigests}}' "$full_image" | grep -oP '(?<=@)[a-zA-Z0-9:]+' || echo "unknown")
        log_info "Image digest: $digest"

        return 0
    else
        log_error "Failed to push image: $full_image"
        return 1
    fi
}

get_image_size() {
    local full_image=$1
    docker inspect "$full_image" --format='{{.Size}}' 2>/dev/null | numfmt --to=iec 2>/dev/null || echo "N/A"
}

################################################################################
# Main Function
################################################################################

main() {
    log_info "Starting Docker build process"
    log_info "Git SHA: $GIT_SHA"
    log_info "Git Branch: $GIT_BRANCH"
    [[ -n "$GIT_TAG" ]] && log_info "Git Tag: $GIT_TAG"

    # Validate prerequisites
    validate_docker
    validate_dockerfile
    validate_build_context

    # Get image name
    local image_name
    image_name=$(get_image_name)
    log_info "Image name: $image_name"

    # Login to registry if credentials provided
    registry_login

    # Build with git SHA tag
    local sha_image
    sha_image=$(build_image "$image_name" "sha-$GIT_SHA") || exit 1

    # Push SHA-tagged image
    push_image "$sha_image" || exit 1

    local image_size
    image_size=$(get_image_size "$sha_image")
    log_info "Image size: $image_size"

    # Build and push additional tags
    if [[ ${#ADDITIONAL_TAGS[@]} -gt 0 ]]; then
        for tag in "${ADDITIONAL_TAGS[@]}"; do
            log_info "Building additional tag: $tag"
            local tagged_image
            tagged_image=$(build_image "$image_name" "$tag") || exit 1
            push_image "$tagged_image" || exit 1
        done
    fi

    # Always build and push 'latest' tag for main branch
    if [[ "$GIT_BRANCH" == "main" ]] || [[ "$GIT_BRANCH" == "master" ]]; then
        log_info "Building latest tag (main branch)"
        local latest_image
        latest_image=$(build_image "$image_name" "latest") || exit 1
        push_image "$latest_image" || exit 1
    fi

    log_success "Docker build process completed successfully"
    log_info "Summary:"
    log_info "  Registry: $REGISTRY"
    log_info "  Image: $image_name"
    log_info "  Primary tag: sha-$GIT_SHA"
    log_info "  Branch: $GIT_BRANCH"
}

################################################################################
# Parse Arguments
################################################################################

while [[ $# -gt 0 ]]; do
    case $1 in
        -r|--registry)
            REGISTRY="$2"
            shift 2
            ;;
        -u|--username)
            USERNAME="$2"
            shift 2
            ;;
        -p|--password)
            PASSWORD="$2"
            shift 2
            ;;
        -t|--tag)
            ADDITIONAL_TAGS+=("$2")
            shift 2
            ;;
        -d|--dockerfile)
            DOCKERFILE="$2"
            shift 2
            ;;
        -c|--context)
            BUILD_CONTEXT="$2"
            shift 2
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
