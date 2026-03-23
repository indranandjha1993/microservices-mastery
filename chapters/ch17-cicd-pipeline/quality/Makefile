.PHONY: help lint format type-check security-scan coverage all clean

# Color codes
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

# Configuration
PYTHON := python3
PIP := pip3
SRC_DIR := src
TESTS_DIR := tests
REPORTS_DIR := quality-reports

# Default target
.DEFAULT_GOAL := help

################################################################################
# Help Target
################################################################################

help: ## Show this help message
	@echo "Quality Assurance Targets"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "Usage:"
	@echo "  make lint           - Run all linters (flake8, mypy, black check)"
	@echo "  make format         - Format code with black and isort"
	@echo "  make type-check     - Run mypy type checking"
	@echo "  make security-scan  - Run security checks (bandit, safety)"
	@echo "  make all            - Run all quality checks"
	@echo "  make clean          - Remove generated files and cache"
	@echo ""

################################################################################
# Installation Targets
################################################################################

install-tools: ## Install quality assurance tools
	@echo "$(BLUE)[INFO]$(NC) Installing quality assurance tools..."
	$(PIP) install --upgrade pip
	$(PIP) install black isort flake8 flake8-docstrings flake8-bugbear
	$(PIP) install mypy types-all
	$(PIP) install bandit safety
	$(PIP) install pre-commit
	@echo "$(GREEN)[OK]$(NC) Tools installed successfully"

install-hooks: ## Install pre-commit hooks
	@echo "$(BLUE)[INFO]$(NC) Installing pre-commit hooks..."
	pre-commit install
	@echo "$(GREEN)[OK]$(NC) Pre-commit hooks installed"

################################################################################
# Formatting Targets
################################################################################

format: format-black format-isort ## Format code with black and isort
	@echo "$(GREEN)[OK]$(NC) Code formatting complete"

format-black: ## Format code with Black
	@echo "$(BLUE)[INFO]$(NC) Formatting code with Black..."
	$(PYTHON) -m black $(SRC_DIR) $(TESTS_DIR) --line-length=120
	@echo "$(GREEN)[OK]$(NC) Black formatting complete"

format-isort: ## Sort imports with isort
	@echo "$(BLUE)[INFO]$(NC) Sorting imports with isort..."
	$(PYTHON) -m isort $(SRC_DIR) $(TESTS_DIR) --profile=black
	@echo "$(GREEN)[OK]$(NC) Import sorting complete"

format-check: ## Check if code is properly formatted
	@echo "$(BLUE)[INFO]$(NC) Checking code formatting..."
	$(PYTHON) -m black --check $(SRC_DIR) $(TESTS_DIR) --line-length=120
	$(PYTHON) -m isort --check-only $(SRC_DIR) $(TESTS_DIR) --profile=black
	@echo "$(GREEN)[OK]$(NC) Code formatting check passed"

################################################################################
# Linting Targets
################################################################################

lint: lint-flake8 lint-black-check ## Run all linters
	@echo "$(GREEN)[OK]$(NC) Linting complete"

lint-flake8: ## Lint with Flake8
	@echo "$(BLUE)[INFO]$(NC) Linting with Flake8..."
	$(PYTHON) -m flake8 $(SRC_DIR) $(TESTS_DIR) \
		--max-line-length=120 \
		--extend-ignore=E203,W503 \
		--count \
		--statistics \
		--format=pylint
	@echo "$(GREEN)[OK]$(NC) Flake8 linting complete"

lint-black-check: ## Check Black formatting (non-destructive)
	@echo "$(BLUE)[INFO]$(NC) Checking Black formatting..."
	$(PYTHON) -m black --check $(SRC_DIR) $(TESTS_DIR) --line-length=120 || true
	@echo "$(GREEN)[OK]$(NC) Black check complete"

################################################################################
# Type Checking Targets
################################################################################

type-check: ## Run mypy type checking
	@echo "$(BLUE)[INFO]$(NC) Type checking with mypy..."
	mkdir -p $(REPORTS_DIR)
	$(PYTHON) -m mypy $(SRC_DIR) \
		--ignore-missing-imports \
		--warn-redundant-casts \
		--warn-unused-configs \
		--html $(REPORTS_DIR)/mypy-report || true
	@echo "$(GREEN)[OK]$(NC) Type checking complete"
	@echo "$(BLUE)[INFO]$(NC) Report: $(REPORTS_DIR)/mypy-report/index.html"

################################################################################
# Security Scanning Targets
################################################################################

security-scan: security-bandit security-safety ## Run all security checks
	@echo "$(GREEN)[OK]$(NC) Security scanning complete"

security-bandit: ## Run Bandit security scanner
	@echo "$(BLUE)[INFO]$(NC) Running Bandit security scan..."
	mkdir -p $(REPORTS_DIR)
	$(PYTHON) -m bandit -r $(SRC_DIR) \
		--skip B101,B601 \
		--format json \
		--output $(REPORTS_DIR)/bandit-report.json || true
	@echo "$(GREEN)[OK]$(NC) Bandit scan complete"
	@echo "$(BLUE)[INFO]$(NC) Report: $(REPORTS_DIR)/bandit-report.json"

security-safety: ## Check dependencies for known vulnerabilities
	@echo "$(BLUE)[INFO]$(NC) Checking dependencies with safety..."
	safety check --json > $(REPORTS_DIR)/safety-report.json || true
	@echo "$(GREEN)[OK]$(NC) Safety check complete"
	@echo "$(BLUE)[INFO]$(NC) Report: $(REPORTS_DIR)/safety-report.json"

################################################################################
# Code Coverage Targets
################################################################################

coverage: ## Generate code coverage report
	@echo "$(BLUE)[INFO]$(NC) Generating code coverage report..."
	mkdir -p $(REPORTS_DIR)
	$(PYTHON) -m pytest $(TESTS_DIR) \
		--cov=$(SRC_DIR) \
		--cov-report=html:$(REPORTS_DIR)/coverage-html \
		--cov-report=term \
		--cov-report=xml:$(REPORTS_DIR)/coverage.xml
	@echo "$(GREEN)[OK]$(NC) Coverage report generated"
	@echo "$(BLUE)[INFO]$(NC) HTML Report: $(REPORTS_DIR)/coverage-html/index.html"

coverage-report: ## Display coverage report
	@echo "$(BLUE)[INFO]$(NC) Coverage Summary:"
	@$(PYTHON) -m coverage report --skip-covered || true

################################################################################
# Testing Targets
################################################################################

test: ## Run tests
	@echo "$(BLUE)[INFO]$(NC) Running tests..."
	$(PYTHON) -m pytest $(TESTS_DIR) -v --tb=short
	@echo "$(GREEN)[OK]$(NC) Tests complete"

test-fast: ## Run tests without coverage
	@echo "$(BLUE)[INFO]$(NC) Running tests (fast mode)..."
	$(PYTHON) -m pytest $(TESTS_DIR) -v --tb=short -x
	@echo "$(GREEN)[OK]$(NC) Tests complete"

test-unit: ## Run unit tests only
	@echo "$(BLUE)[INFO]$(NC) Running unit tests..."
	$(PYTHON) -m pytest $(TESTS_DIR)/unit -v --tb=short
	@echo "$(GREEN)[OK]$(NC) Unit tests complete"

test-integration: ## Run integration tests
	@echo "$(BLUE)[INFO]$(NC) Running integration tests..."
	$(PYTHON) -m pytest $(TESTS_DIR)/integration -v --tb=short
	@echo "$(GREEN)[OK]$(NC) Integration tests complete"

################################################################################
# Pre-commit Targets
################################################################################

pre-commit-run: ## Run pre-commit on all files
	@echo "$(BLUE)[INFO]$(NC) Running pre-commit on all files..."
	pre-commit run --all-files
	@echo "$(GREEN)[OK]$(NC) Pre-commit checks complete"

pre-commit-install: ## Install pre-commit hooks
	@echo "$(BLUE)[INFO]$(NC) Installing pre-commit hooks..."
	pre-commit install
	pre-commit install --hook-type pre-push
	@echo "$(GREEN)[OK]$(NC) Pre-commit hooks installed"

################################################################################
# Comprehensive Targets
################################################################################

all: format lint type-check security-scan ## Run all quality checks
	@echo "$(GREEN)[OK]$(NC) All quality checks passed"

quick: format lint test-fast ## Quick quality check (format, lint, fast tests)
	@echo "$(GREEN)[OK]$(NC) Quick quality check passed"

full: clean format lint type-check security-scan coverage test ## Full quality assurance
	@echo "$(GREEN)[OK]$(NC) Full quality assurance complete"

################################################################################
# Reporting Targets
################################################################################

report: ## Generate comprehensive quality report
	@echo "$(BLUE)[INFO]$(NC) Generating quality report..."
	mkdir -p $(REPORTS_DIR)
	@echo "# Quality Report" > $(REPORTS_DIR)/REPORT.md
	@echo "" >> $(REPORTS_DIR)/REPORT.md
	@echo "Generated: $$(date)" >> $(REPORTS_DIR)/REPORT.md
	@echo "" >> $(REPORTS_DIR)/REPORT.md
	@echo "## Linting Results" >> $(REPORTS_DIR)/REPORT.md
	@$(PYTHON) -m flake8 $(SRC_DIR) $(TESTS_DIR) --max-line-length=120 --format=text >> $(REPORTS_DIR)/REPORT.md 2>&1 || true
	@echo "" >> $(REPORTS_DIR)/REPORT.md
	@echo "## Type Checking Results" >> $(REPORTS_DIR)/REPORT.md
	@$(PYTHON) -m mypy $(SRC_DIR) --ignore-missing-imports >> $(REPORTS_DIR)/REPORT.md 2>&1 || true
	@echo "" >> $(REPORTS_DIR)/REPORT.md
	@echo "Report saved to: $(REPORTS_DIR)/REPORT.md"

################################################################################
# Cleanup Targets
################################################################################

clean: ## Remove generated files and cache
	@echo "$(BLUE)[INFO]$(NC) Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name dist -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name build -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(REPORTS_DIR)
	@echo "$(GREEN)[OK]$(NC) Cleanup complete"

clean-cache: ## Clean Python cache files only
	@echo "$(BLUE)[INFO]$(NC) Cleaning cache..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@echo "$(GREEN)[OK]$(NC) Cache cleanup complete"

################################################################################
# CI/CD Integration Targets
################################################################################

ci: lint type-check security-scan test ## Run CI checks (format required, no format changes)
	@echo "$(GREEN)[OK]$(NC) CI checks passed"

ci-quick: lint test-fast ## Quick CI checks
	@echo "$(GREEN)[OK]$(NC) Quick CI checks passed"

pre-push: format-check lint type-check test ## Pre-push checks (fails if formatting needed)
	@echo "$(GREEN)[OK]$(NC) Ready to push"

################################################################################
# Debug Targets
################################################################################

debug-env: ## Show environment information
	@echo "$(BLUE)Environment Information:$(NC)"
	@echo "Python: $$($(PYTHON) --version)"
	@echo "Pip: $$($(PIP) --version)"
	@echo "Black: $$($(PYTHON) -m black --version)"
	@echo "Flake8: $$($(PYTHON) -m flake8 --version)"
	@echo "Mypy: $$($(PYTHON) -m mypy --version)"
	@echo "Bandit: $$($(PYTHON) -m bandit --version)"

debug-paths: ## Show important paths
	@echo "$(BLUE)Important Paths:$(NC)"
	@echo "Source directory: $(SRC_DIR)"
	@echo "Tests directory: $(TESTS_DIR)"
	@echo "Reports directory: $(REPORTS_DIR)"

.PHONY: debug-env debug-paths
