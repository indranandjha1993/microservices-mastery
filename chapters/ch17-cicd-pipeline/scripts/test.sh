#!/bin/bash

################################################################################
# Test Script for Running Tests in Docker
#
# This script runs tests in a Docker container with proper isolation and
# generates coverage reports. Supports unit, integration, and E2E tests.
#
# Usage:
#   ./scripts/test.sh [OPTIONS]
#
# Options:
#   -i, --image       Docker image to use (default: Dockerfile.test)
#   -t, --type        Test type: unit|integration|e2e|all (default: all)
#   -c, --coverage    Generate coverage report (default: true)
#   --html            Generate HTML coverage report
#   -v, --verbose     Verbose output
#   -h, --help        Show this help message
#
# Examples:
#   ./scripts/test.sh
#   ./scripts/test.sh --type unit --html
#   ./scripts/test.sh --type integration --verbose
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
TEST_IMAGE="test-image:latest"
TEST_TYPE="all"
GENERATE_COVERAGE=true
GENERATE_HTML=false
VERBOSE=false
DOCKERFILE_TEST="docker/Dockerfile.test"

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
REPORTS_DIR="$PROJECT_ROOT/test-reports"
COVERAGE_DIR="$REPORTS_DIR/coverage"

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
    head -n 28 "$0" | tail -n +3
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
    if [[ ! -f "$DOCKERFILE_TEST" ]]; then
        log_error "Test Dockerfile not found: $DOCKERFILE_TEST"
        exit 1
    fi

    log_success "Test Dockerfile found: $DOCKERFILE_TEST"
}

build_test_image() {
    log_info "Building test image from $DOCKERFILE_TEST"

    if docker build \
        --file "$DOCKERFILE_TEST" \
        --tag "$TEST_IMAGE" \
        --label "test.build.date=$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
        "$PROJECT_ROOT"; then
        log_success "Test image built successfully: $TEST_IMAGE"
        return 0
    else
        log_error "Failed to build test image"
        return 1
    fi
}

create_report_dirs() {
    log_info "Creating report directories"

    mkdir -p "$REPORTS_DIR"
    mkdir -p "$COVERAGE_DIR"

    log_success "Report directories ready: $REPORTS_DIR"
}

run_unit_tests() {
    log_info "Running unit tests"

    local docker_args=(
        "--rm"
        "-v" "$REPORTS_DIR:/reports"
        "-e" "PYTHONUNBUFFERED=1"
    )

    if [[ "$VERBOSE" == "true" ]]; then
        docker_args+=("-e" "PYTEST_VERBOSE=1")
    fi

    if docker run "${docker_args[@]}" "$TEST_IMAGE" \
        pytest tests/unit \
            -v \
            --tb=short \
            $(if [[ "$GENERATE_COVERAGE" == "true" ]]; then echo "--cov=src --cov-report=xml:/reports/coverage-unit.xml --cov-report=term"; fi) \
            --junit-xml=/reports/junit-unit.xml; then
        log_success "Unit tests passed"
        return 0
    else
        log_error "Unit tests failed"
        return 1
    fi
}

run_integration_tests() {
    log_info "Running integration tests"

    local docker_args=(
        "--rm"
        "-v" "$REPORTS_DIR:/reports"
        "-e" "PYTHONUNBUFFERED=1"
    )

    if [[ "$VERBOSE" == "true" ]]; then
        docker_args+=("-e" "PYTEST_VERBOSE=1")
    fi

    if docker run "${docker_args[@]}" "$TEST_IMAGE" \
        pytest tests/integration \
            -v \
            --tb=short \
            $(if [[ "$GENERATE_COVERAGE" == "true" ]]; then echo "--cov=src --cov-report=xml:/reports/coverage-integration.xml --cov-report=term"; fi) \
            --junit-xml=/reports/junit-integration.xml; then
        log_success "Integration tests passed"
        return 0
    else
        log_error "Integration tests failed"
        return 1
    fi
}

run_e2e_tests() {
    log_info "Running E2E tests"

    local docker_args=(
        "--rm"
        "-v" "$REPORTS_DIR:/reports"
        "-e" "PYTHONUNBUFFERED=1"
    )

    if [[ "$VERBOSE" == "true" ]]; then
        docker_args+=("-e" "PYTEST_VERBOSE=1")
    fi

    if docker run "${docker_args[@]}" "$TEST_IMAGE" \
        pytest tests/e2e \
            -v \
            --tb=short \
            --junit-xml=/reports/junit-e2e.xml; then
        log_success "E2E tests passed"
        return 0
    else
        log_error "E2E tests failed"
        return 1
    fi
}

combine_coverage_reports() {
    if [[ "$GENERATE_COVERAGE" != "true" ]]; then
        return
    fi

    log_info "Combining coverage reports"

    local coverage_files=(
        "$REPORTS_DIR/coverage-unit.xml"
        "$REPORTS_DIR/coverage-integration.xml"
    )

    # Check if coverage files exist
    local files_exist=false
    for file in "${coverage_files[@]}"; do
        if [[ -f "$file" ]]; then
            files_exist=true
            break
        fi
    done

    if [[ "$files_exist" == "false" ]]; then
        log_warn "No coverage files found to combine"
        return
    fi

    # Use coverage.py to combine reports
    docker run --rm \
        -v "$REPORTS_DIR:/reports" \
        -v "$PROJECT_ROOT:/workspace" \
        -w /workspace \
        "$TEST_IMAGE" \
        bash -c "coverage combine || true"

    if [[ "$GENERATE_HTML" == "true" ]]; then
        log_info "Generating HTML coverage report"
        docker run --rm \
            -v "$REPORTS_DIR:/reports" \
            -v "$PROJECT_ROOT:/workspace" \
            -w /workspace \
            "$TEST_IMAGE" \
            bash -c "coverage html --directory=/reports/coverage-html || true"

        if [[ -d "$REPORTS_DIR/coverage-html" ]]; then
            log_success "HTML coverage report generated: $REPORTS_DIR/coverage-html/index.html"
        fi
    fi
}

generate_summary_report() {
    log_info "Generating test summary report"

    local summary_file="$REPORTS_DIR/summary.txt"

    {
        echo "========================================"
        echo "Test Execution Summary"
        echo "========================================"
        echo "Date: $(date -u +'%Y-%m-%d %H:%M:%S UTC')"
        echo "Test Type: $TEST_TYPE"
        echo ""
        echo "Report Location: $REPORTS_DIR"
        echo ""
        echo "Test Reports:"
        echo "  - Unit Tests: $REPORTS_DIR/junit-unit.xml"
        echo "  - Integration Tests: $REPORTS_DIR/junit-integration.xml"
        echo "  - E2E Tests: $REPORTS_DIR/junit-e2e.xml"
        echo ""

        if [[ "$GENERATE_COVERAGE" == "true" ]]; then
            echo "Coverage Reports:"
            echo "  - XML: $REPORTS_DIR/coverage-*.xml"
            if [[ "$GENERATE_HTML" == "true" ]]; then
                echo "  - HTML: $REPORTS_DIR/coverage-html/index.html"
            fi
            echo ""
        fi

        echo "JUnit XML Summary:"
        if [[ -f "$REPORTS_DIR/junit-unit.xml" ]]; then
            echo "  Unit: $(grep -oP '(?<=tests=")[^"]*' "$REPORTS_DIR/junit-unit.xml" || echo "N/A")"
        fi
        if [[ -f "$REPORTS_DIR/junit-integration.xml" ]]; then
            echo "  Integration: $(grep -oP '(?<=tests=")[^"]*' "$REPORTS_DIR/junit-integration.xml" || echo "N/A")"
        fi
        if [[ -f "$REPORTS_DIR/junit-e2e.xml" ]]; then
            echo "  E2E: $(grep -oP '(?<=tests=")[^"]*' "$REPORTS_DIR/junit-e2e.xml" || echo "N/A")"
        fi
        echo ""
        echo "========================================"
    } | tee "$summary_file"

    log_success "Summary report saved: $summary_file"
}

cleanup() {
    log_info "Cleaning up test containers"
    # Clean up any dangling containers from test runs
    docker container prune -f > /dev/null 2>&1 || true
}

################################################################################
# Main Function
################################################################################

main() {
    log_info "Starting test execution"

    trap cleanup EXIT

    # Validate prerequisites
    validate_docker
    validate_dockerfile

    # Build test image
    build_test_image || exit 1

    # Create report directories
    create_report_dirs

    # Run tests based on type
    local exit_code=0

    case "$TEST_TYPE" in
        unit)
            run_unit_tests || exit_code=$?
            ;;
        integration)
            run_integration_tests || exit_code=$?
            ;;
        e2e)
            run_e2e_tests || exit_code=$?
            ;;
        all)
            run_unit_tests || exit_code=$?
            run_integration_tests || exit_code=$?
            run_e2e_tests || exit_code=$?
            ;;
        *)
            log_error "Unknown test type: $TEST_TYPE"
            exit 1
            ;;
    esac

    # Process coverage and generate reports
    combine_coverage_reports
    generate_summary_report

    if [[ $exit_code -ne 0 ]]; then
        log_error "Test execution failed with exit code $exit_code"
        exit $exit_code
    fi

    log_success "All tests passed successfully"
    log_info "Reports saved to: $REPORTS_DIR"
}

################################################################################
# Parse Arguments
################################################################################

while [[ $# -gt 0 ]]; do
    case $1 in
        -i|--image)
            TEST_IMAGE="$2"
            shift 2
            ;;
        -t|--type)
            TEST_TYPE="$2"
            shift 2
            ;;
        -c|--coverage)
            GENERATE_COVERAGE="$2"
            shift 2
            ;;
        --html)
            GENERATE_HTML=true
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
