"""
Consul Service Discovery and Client

This module demonstrates how to discover services from Consul
and make requests to them with client-side load balancing.
"""

import asyncio
import json
import logging
import random
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ServiceInstance:
    """Represents a service instance"""
    id: str
    name: str
    address: str
    port: int
    tags: List[str]
    metadata: Dict[str, str]
    status: str = "passing"

    def get_url(self) -> str:
        """Get the service URL"""
        return f"http://{self.address}:{self.port}"


class ServiceDiscoveryClient:
    """Client for service discovery using Consul"""

    def __init__(self, consul_host: str = "localhost", consul_port: int = 8500):
        self.consul_host = consul_host
        self.consul_port = consul_port
        self.consul_url = f"http://{consul_host}:{consul_port}"
        self.http_client = httpx.Client(timeout=10.0)
        self.cache: Dict[str, List[ServiceInstance]] = {}
        self.cache_ttl = 10  # seconds

    def discover(
        self,
        service_name: str,
        tag: Optional[str] = None,
        passing_only: bool = True
    ) -> List[ServiceInstance]:
        """Discover healthy instances of a service"""

        url = f"{self.consul_url}/v1/health/service/{service_name}"

        params = {}
        if passing_only:
            params["passing"] = "true"
        if tag:
            params["tag"] = tag

        try:
            logger.info(f"Discovering service: {service_name}")
            response = self.http_client.get(url, params=params)

            if response.status_code != 200:
                logger.error(f"Failed to discover service: {response.text}")
                return []

            instances = []
            data = response.json()

            for entry in data:
                service = entry["Service"]
                instance = ServiceInstance(
                    id=service["ID"],
                    name=service["Service"],
                    address=service["Address"],
                    port=service["Port"],
                    tags=service.get("Tags", []),
                    metadata=service.get("Meta", {})
                )
                instances.append(instance)

            logger.info(f"Found {len(instances)} instances of {service_name}")
            return instances

        except Exception as e:
            logger.error(f"Error discovering service: {e}")
            return []

    def discover_by_tag(
        self,
        tag: str,
        passing_only: bool = True
    ) -> List[ServiceInstance]:
        """Discover services by tag"""

        url = f"{self.consul_url}/v1/catalog/services"

        try:
            response = self.http_client.get(url)

            if response.status_code != 200:
                logger.error(f"Failed to list services: {response.text}")
                return []

            services_with_tag = []
            data = response.json()

            for service_name, tags in data.items():
                if tag in tags:
                    instances = self.discover(service_name, tag, passing_only)
                    services_with_tag.extend(instances)

            return services_with_tag

        except Exception as e:
            logger.error(f"Error discovering services by tag: {e}")
            return []

    def get_service_info(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Get service metadata from Consul"""

        url = f"{self.consul_url}/v1/catalog/service/{service_name}"

        try:
            response = self.http_client.get(url)

            if response.status_code == 200:
                data = response.json()
                if data:
                    return {
                        "name": service_name,
                        "instances": len(data),
                        "metadata": data[0].get("ServiceMeta", {}) if data else {}
                    }

            return None

        except Exception as e:
            logger.error(f"Error getting service info: {e}")
            return None


class LoadBalancer:
    """Client-side load balancer"""

    def __init__(self, discovery_client: ServiceDiscoveryClient):
        self.discovery_client = discovery_client
        self.http_client = httpx.AsyncClient(timeout=10.0)

    async def call_service(
        self,
        service_name: str,
        path: str = "/",
        method: str = "GET",
        strategy: str = "round-robin",
        **kwargs
    ) -> Optional[httpx.Response]:
        """Call a service with load balancing"""

        # Discover instances
        instances = self.discovery_client.discover(service_name)

        if not instances:
            logger.error(f"No instances available for {service_name}")
            return None

        # Select instance based on strategy
        instance = self._select_instance(instances, strategy)
        logger.info(f"Selected instance: {instance.id} at {instance.get_url()}")

        # Make request
        url = f"{instance.get_url()}{path}"

        try:
            response = await self.http_client.request(
                method=method,
                url=url,
                **kwargs
            )

            logger.info(f"Response status: {response.status_code}")
            return response

        except Exception as e:
            logger.error(f"Error calling service: {e}")
            return None

    @staticmethod
    def _select_instance(
        instances: List[ServiceInstance],
        strategy: str = "round-robin"
    ) -> ServiceInstance:
        """Select instance based on strategy"""

        if strategy == "random":
            return random.choice(instances)
        elif strategy == "least-connections":
            # Simple mock: just return first for demo
            return instances[0]
        else:  # round-robin
            return instances[0]


async def demo_discovery():
    """Demonstrate service discovery"""

    discovery = ServiceDiscoveryClient(
        consul_host="localhost",
        consul_port=8500
    )

    # Wait for services to be registered
    logger.info("Waiting for services to register...")
    await asyncio.sleep(5)

    # Discover user service
    logger.info("\n=== Discovering User Service ===")
    user_instances = discovery.discover("user-service")

    for instance in user_instances:
        print(f"Found: {instance.id} at {instance.get_url()}")
        print(f"  Tags: {instance.tags}")
        print(f"  Metadata: {instance.metadata}")

    # Discover product service
    logger.info("\n=== Discovering Product Service ===")
    product_instances = discovery.discover("product-service")

    for instance in product_instances:
        print(f"Found: {instance.id} at {instance.get_url()}")

    # Get service info
    logger.info("\n=== Service Information ===")
    user_info = discovery.get_service_info("user-service")
    if user_info:
        print(f"User Service: {user_info}")

    product_info = discovery.get_service_info("product-service")
    if product_info:
        print(f"Product Service: {product_info}")

    # Test load balancer
    logger.info("\n=== Testing Load Balancer ===")
    load_balancer = LoadBalancer(discovery)

    response = await load_balancer.call_service(
        "user-service",
        path="/get",
        method="GET"
    )

    if response:
        print(f"Response: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")

    # List all services
    logger.info("\n=== All Registered Services ===")
    url = f"{discovery.consul_url}/v1/catalog/services"

    try:
        response = discovery.http_client.get(url)
        if response.status_code == 200:
            services = response.json()
            for service_name, tags in services.items():
                print(f"{service_name}: {tags}")

    except Exception as e:
        logger.error(f"Error listing services: {e}")


if __name__ == "__main__":
    asyncio.run(demo_discovery())
