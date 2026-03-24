"""Root conftest for test configuration."""

import os
import pytest
from datetime import datetime, timezone


# Configure pytest plugins
pytest_plugins = [
    "integration.conftest",
]


# Environment setup
def pytest_configure(config):
    """Configure test environment."""
    os.environ.setdefault("ENVIRONMENT", "test")
    os.environ.setdefault("LOG_LEVEL", "CRITICAL")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")


# Custom markers
def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line(
        "markers",
        "unit: mark test as unit test",
    )
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test",
    )
    config.addinivalue_line(
        "markers",
        "e2e: mark test as end-to-end test",
    )
    config.addinivalue_line(
        "markers",
        "performance: mark test as performance test",
    )
    config.addinivalue_line(
        "markers",
        "slow: mark test as slow running",
    )


# Fixtures
@pytest.fixture
def snapshot_timestamp():
    """Get consistent timestamp for snapshots."""
    return datetime.now(timezone.utc).isoformat()


@pytest.fixture
def capture_requests(monkeypatch):
    """Capture HTTP requests for inspection."""
    captured = []

    def captured_request(*args, **kwargs):
        captured.append({"args": args, "kwargs": kwargs})

    return captured
