"""
Consul Service Registration

This module demonstrates how to register services with Consul,
including health checks and automatic deregistration.
"""

import asyncio
import json
import logging
import os
from typing import Optional, Dict, Any
from dataclasses import dataclass
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class HealthCheck:
    """Health check configuration"""
    http: str  # HTTP endpoint for health check
    interval: str = "10s"  # Check interval
    timeout: str = "5s"  # Check timeout
    deregister_critical_service_after: str = "30s"  # Auto-deregister if unhealthy


@dataclass
class ServiceRegistration:
    """Service registration configuration"""
    id: str
    name: str
    address: str
    port: int
    tags: list = None
    meta: Dict[str, str] = None
    check: Optional[HealthCheck] = None
    enable_tag_override: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to Consul API format"""
        data = {
            "ID": self.id,
            "Name": self.name,
            "Address": self.address,
            "Port": self.port,
            "EnableTagOverride": self.enable_tag_override
        }

        if self.tags:
            data["Tags"] = self.tags

        if self.meta:
            data["Meta"] = self.meta

        if self.check:
            data["Check"] = {
                "HTTP": self.check.http,
                "Interval": self.check.interval,
                "Timeout": self.check.timeout,
                "DeregisterCriticalServiceAfter": self.check.deregister_critical_service_after
            }

        return data


class ConsulClient:
    """Consul HTTP API client"""

    def __init__(self, host: str = "localhost", port: int = 8500):
        self.base_url = f"http://{host}:{port}"
        self.client = httpx.Client(timeout=10.0)

    async def register_service(self, service: ServiceRegistration) -> bool:
        """Register a service with Consul"""
        url = f"{self.base_url}/v1/agent/service/register"

        try:
            logger.info(f"Registering service: {service.name} ({service.id})")
            response = self.client.put(url, json=service.to_dict())

            if response.status_code == 200:
                logger.info(f"Successfully registered {service.name}")
                return True
            else:
                logger.error(f"Failed to register service: {response.text}")
                return False

        except Exception as e:
            logger.error(f"Error registering service: {e}")
            return False

    async def deregister_service(self, service_id: str) -> bool:
        """Deregister a service from Consul"""
        url = f"{self.base_url}/v1/agent/service/deregister/{service_id}"

        try:
            logger.info(f"Deregistering service: {service_id}")
            response = self.client.put(url)

            if response.status_code == 200:
                logger.info(f"Successfully deregistered {service_id}")
                return True
            else:
                logger.error(f"Failed to deregister service: {response.text}")
                return False

        except Exception as e:
            logger.error(f"Error deregistering service: {e}")
            return False

    def get_service(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Get service details from Consul"""
        url = f"{self.base_url}/v1/catalog/service/{service_name}"

        try:
            response = self.client.get(url)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get service: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error getting service: {e}")
            return None

    def list_services(self) -> Optional[Dict[str, Any]]:
        """List all registered services"""
        url = f"{self.base_url}/v1/catalog/services"

        try:
            response = self.client.get(url)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to list services: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error listing services: {e}")
            return None

    def get_health(self, service_name: str, passing_only: bool = True) -> Optional[list]:
        """Get healthy instances of a service"""
        url = f"{self.base_url}/v1/health/service/{service_name}"

        params = {}
        if passing_only:
            params["passing"] = "true"

        try:
            response = self.client.get(url, params=params)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get health: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error getting health: {e}")
            return None


async def register_services():
    """Register sample services with Consul"""

    client = ConsulClient(host="localhost", port=8500)

    # Wait for Consul to be ready
    logger.info("Waiting for Consul to be ready...")
    for i in range(30):
        try:
            services = client.list_services()
            if services is not None:
                logger.info("Consul is ready!")
                break
        except Exception:
            pass

        if i == 29:
            logger.error("Consul did not start in time")
            return

        await asyncio.sleep(1)

    # Register user service
    user_service = ServiceRegistration(
        id="user-service-1",
        name="user-service",
        address="user-service",  # Docker network hostname
        port=80,
        tags=["http", "api", "users"],
        meta={"version": "1.0", "environment": "docker"},
        check=HealthCheck(
            http="http://user-service:80/status/200",
            interval="10s",
            timeout="5s"
        )
    )

    # Register product service
    product_service = ServiceRegistration(
        id="product-service-1",
        name="product-service",
        address="product-service",
        port=80,
        tags=["http", "api", "products"],
        meta={"version": "1.0", "environment": "docker"},
        check=HealthCheck(
            http="http://product-service:80/status/200",
            interval="10s",
            timeout="5s"
        )
    )

    # Register order service
    order_service = ServiceRegistration(
        id="order-service-1",
        name="order-service",
        address="order-service",
        port=80,
        tags=["http", "api", "orders"],
        meta={"version": "1.0", "environment": "docker"},
        check=HealthCheck(
            http="http://order-service:80/status/200",
            interval="10s",
            timeout="5s"
        )
    )

    # Register all services
    services = [user_service, product_service, order_service]

    for service in services:
        await client.register_service(service)

    # Give health checks time to run
    await asyncio.sleep(2)

    # Display registered services
    logger.info("\n=== Registered Services ===")
    all_services = client.list_services()
    if all_services:
        for service_name in all_services:
            print(f"\nService: {service_name}")
            service_instances = client.get_service(service_name)
            if service_instances:
                for instance in service_instances:
                    print(
                        f"  - {instance['ServiceID']}: "
                        f"{instance['ServiceAddress']}:{instance['ServicePort']}"
                    )

    logger.info("\n=== Health Status ===")
    for service_name in ["user-service", "product-service", "order-service"]:
        health = client.get_health(service_name)
        if health:
            print(f"\n{service_name}:")
            for instance in health:
                status = instance["Checks"][-1]["Status"] if instance["Checks"] else "unknown"
                print(f"  - {instance['Service']['ID']}: {status}")


if __name__ == "__main__":
    asyncio.run(register_services())
