"""mTLS configuration for service-to-service authentication."""

import ssl
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class MTLSConfig:
    """Configuration for mutual TLS authentication."""

    client_cert_path: Path
    client_key_path: Path
    ca_cert_path: Path
    server_name: Optional[str] = None
    verify_hostname: bool = True
    min_tls_version: ssl.TLSVersion = ssl.TLSVersion.TLSv1_2


class MTLSContext:
    """Manages mTLS SSL/TLS context creation."""

    @staticmethod
    def create_client_context(config: MTLSConfig) -> ssl.SSLContext:
        """
        Create SSL context for client-side mTLS.

        Args:
            config: mTLS configuration

        Returns:
            Configured SSL context

        Raises:
            FileNotFoundError: If certificate files don't exist
            ssl.SSLError: If context creation fails
        """
        # Verify certificate files exist
        if not config.client_cert_path.exists():
            raise FileNotFoundError(
                f"Client certificate not found: {config.client_cert_path}"
            )
        if not config.client_key_path.exists():
            raise FileNotFoundError(
                f"Client key not found: {config.client_key_path}"
            )
        if not config.ca_cert_path.exists():
            raise FileNotFoundError(
                f"CA certificate not found: {config.ca_cert_path}"
            )

        # Create SSL context
        context = ssl.create_default_context()

        # Load CA certificate for server verification
        context.load_verify_locations(config.ca_cert_path)

        # Load client certificate and key
        context.load_cert_chain(
            certfile=config.client_cert_path,
            keyfile=config.client_key_path,
        )

        # Set minimum TLS version
        context.minimum_version = config.min_tls_version

        # Configure hostname verification
        if config.verify_hostname and config.server_name:
            context.check_hostname = True
            context.verify_mode = ssl.CERT_REQUIRED
        else:
            context.check_hostname = False

        return context

    @staticmethod
    def create_server_context(
        cert_path: Path,
        key_path: Path,
        ca_cert_path: Optional[Path] = None,
        min_tls_version: ssl.TLSVersion = ssl.TLSVersion.TLSv1_2,
    ) -> ssl.SSLContext:
        """
        Create SSL context for server-side mTLS.

        Args:
            cert_path: Path to server certificate
            key_path: Path to server key
            ca_cert_path: Path to CA certificate for client verification
            min_tls_version: Minimum TLS version

        Returns:
            Configured SSL context

        Raises:
            FileNotFoundError: If certificate files don't exist
        """
        if not cert_path.exists():
            raise FileNotFoundError(f"Certificate not found: {cert_path}")
        if not key_path.exists():
            raise FileNotFoundError(f"Key not found: {key_path}")

        # Create SSL context with server purpose
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

        # Load certificate and key
        context.load_cert_chain(certfile=cert_path, keyfile=key_path)

        # Set minimum TLS version
        context.minimum_version = min_tls_version

        # Require client certificate if CA is provided
        if ca_cert_path:
            if not ca_cert_path.exists():
                raise FileNotFoundError(f"CA certificate not found: {ca_cert_path}")
            context.load_verify_locations(ca_cert_path)
            context.verify_mode = ssl.CERT_REQUIRED
        else:
            context.verify_mode = ssl.CERT_NONE

        return context


class MTLSClientFactory:
    """Factory for creating mTLS-enabled HTTP clients."""

    @staticmethod
    def create_httpx_client(config: MTLSConfig):
        """
        Create httpx client with mTLS support.

        Args:
            config: mTLS configuration

        Returns:
            Configured httpx.Client instance
        """
        import httpx

        ssl_context = MTLSContext.create_client_context(config)

        return httpx.Client(
            verify=ssl_context,
        )

    @staticmethod
    async def create_async_httpx_client(config: MTLSConfig):
        """
        Create async httpx client with mTLS support.

        Args:
            config: mTLS configuration

        Returns:
            Configured httpx.AsyncClient instance
        """
        import httpx

        ssl_context = MTLSContext.create_client_context(config)

        return httpx.AsyncClient(
            verify=ssl_context,
        )


class MTLSServiceRegistry:
    """Registry of service mTLS configurations."""

    def __init__(self):
        """Initialize service registry."""
        self.services: dict[str, MTLSConfig] = {}

    def register_service(
        self,
        service_id: str,
        client_cert_path: str,
        client_key_path: str,
        ca_cert_path: str,
        server_name: Optional[str] = None,
    ) -> None:
        """
        Register a service with mTLS configuration.

        Args:
            service_id: Service identifier
            client_cert_path: Path to client certificate
            client_key_path: Path to client key
            ca_cert_path: Path to CA certificate
            server_name: Server name for SNI
        """
        config = MTLSConfig(
            client_cert_path=Path(client_cert_path),
            client_key_path=Path(client_key_path),
            ca_cert_path=Path(ca_cert_path),
            server_name=server_name,
        )
        self.services[service_id] = config

    def get_client_context(self, service_id: str) -> ssl.SSLContext:
        """
        Get SSL context for a registered service.

        Args:
            service_id: Service identifier

        Returns:
            SSL context

        Raises:
            ValueError: If service not found
        """
        if service_id not in self.services:
            raise ValueError(f"Service not registered: {service_id}")

        config = self.services[service_id]
        return MTLSContext.create_client_context(config)

    def get_httpx_client(self, service_id: str):
        """
        Get httpx client for a registered service.

        Args:
            service_id: Service identifier

        Returns:
            httpx.Client instance

        Raises:
            ValueError: If service not found
        """
        if service_id not in self.services:
            raise ValueError(f"Service not registered: {service_id}")

        return MTLSClientFactory.create_httpx_client(self.services[service_id])


# Example usage and configuration
MTLS_EXAMPLE_CONFIG = """
# Example mTLS configuration for service-to-service communication

from pathlib import Path
from mtls_config import MTLSConfig, MTLSContext, MTLSServiceRegistry

# Option 1: Direct context creation
config = MTLSConfig(
    client_cert_path=Path("/path/to/client.crt"),
    client_key_path=Path("/path/to/client.key"),
    ca_cert_path=Path("/path/to/ca.crt"),
    server_name="payment-service.internal",
    verify_hostname=True,
)

ssl_context = MTLSContext.create_client_context(config)

# Option 2: Using service registry
registry = MTLSServiceRegistry()
registry.register_service(
    "payment-service",
    client_cert_path="/path/to/client.crt",
    client_key_path="/path/to/client.key",
    ca_cert_path="/path/to/ca.crt",
    server_name="payment-service.internal",
)

# Use client for requests
import httpx
client = registry.get_httpx_client("payment-service")
response = client.get("https://payment-service.internal:8443/api/payments")

# Option 3: Server-side mTLS
server_context = MTLSContext.create_server_context(
    cert_path=Path("/path/to/server.crt"),
    key_path=Path("/path/to/server.key"),
    ca_cert_path=Path("/path/to/ca.crt"),
)

# Use with uvicorn or other ASGI server
# uvicorn.run(app, host="0.0.0.0", port=8443, ssl_context=server_context)
"""
