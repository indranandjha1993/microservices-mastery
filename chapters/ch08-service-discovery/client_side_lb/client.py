"""
Client-Side Load Balancing Example

This module demonstrates client-side load balancing where the client
is responsible for selecting which service instance to call.
"""

import asyncio
import time
import logging
from typing import List, Optional, Dict, Any
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ServiceClient:
    """
    Service client with client-side load balancing.

    Features:
    - Automatic instance discovery
    - Multiple load balancing strategies
    - Retry logic with backoff
    - Circuit breaker pattern
    - Request timeout and health checks
    """

    def __init__(
        self,
        service_name: str,
        strategy: str = "round_robin",
        timeout: float = 10.0,
        max_retries: int = 3,
        retry_backoff: float = 1.0
    ):
        self.service_name = service_name
        self.strategy = strategy
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff
        self.instances: List[Dict[str, Any]] = []
        self.current_index = 0
        self.http_client = httpx.AsyncClient(timeout=timeout)

    async def add_instance(
        self,
        host: str,
        port: int,
        weight: float = 1.0
    ):
        """Add a service instance"""
        instance = {
            "host": host,
            "port": port,
            "url": f"http://{host}:{port}",
            "weight": weight,
            "healthy": True,
            "failed_attempts": 0
        }
        self.instances.append(instance)
        logger.info(f"Added instance: {host}:{port}")

    async def set_instances(self, instances: List[Dict[str, Any]]):
        """Set instances from discovery service"""
        self.instances = instances
        logger.info(f"Updated {len(instances)} instances for {self.service_name}")

    def _select_instance(self) -> Optional[Dict[str, Any]]:
        """Select instance based on configured strategy"""

        if not self.instances:
            return None

        # Filter healthy instances
        healthy = [inst for inst in self.instances if inst.get("healthy", True)]

        if not healthy:
            logger.warning("No healthy instances, using all instances")
            healthy = self.instances

        if self.strategy == "round_robin":
            selected = healthy[self.current_index % len(healthy)]
            self.current_index += 1
            return selected

        elif self.strategy == "weighted_round_robin":
            total_weight = sum(inst.get("weight", 1.0) for inst in healthy)
            pick = (self.current_index % int(total_weight)) + 1
            self.current_index += 1

            cumulative = 0
            for instance in healthy:
                cumulative += instance.get("weight", 1.0)
                if cumulative >= pick:
                    return instance

            return healthy[0]

        elif self.strategy == "random":
            import random
            return random.choice(healthy)

        else:  # Default to round robin
            selected = healthy[self.current_index % len(healthy)]
            self.current_index += 1
            return selected

    async def request(
        self,
        path: str = "/",
        method: str = "GET",
        **kwargs
    ) -> Optional[httpx.Response]:
        """
        Make a request to the service with automatic load balancing
        and retry logic.
        """

        last_error = None

        for attempt in range(self.max_retries):
            try:
                instance = self._select_instance()

                if not instance:
                    logger.error(f"No instances available for {self.service_name}")
                    return None

                url = f"{instance['url']}{path}"

                logger.info(
                    f"[Attempt {attempt + 1}/{self.max_retries}] "
                    f"Calling {url}"
                )

                response = await self.http_client.request(
                    method=method,
                    url=url,
                    **kwargs
                )

                # Mark instance as healthy
                instance["healthy"] = True
                instance["failed_attempts"] = 0

                logger.info(
                    f"Success: {response.status_code} from {instance['url']}"
                )

                return response

            except httpx.TimeoutException as e:
                last_error = e
                logger.warning(
                    f"Timeout on attempt {attempt + 1}/{self.max_retries}"
                )

                # Mark instance as unhealthy
                if instance:
                    instance["failed_attempts"] += 1
                    if instance["failed_attempts"] >= 3:
                        instance["healthy"] = False
                        logger.warning(f"Marked {instance['url']} as unhealthy")

            except Exception as e:
                last_error = e
                logger.error(f"Error on attempt {attempt + 1}/{self.max_retries}: {e}")

                if instance:
                    instance["failed_attempts"] += 1

            # Exponential backoff
            if attempt < self.max_retries - 1:
                wait_time = self.retry_backoff ** attempt
                logger.info(f"Waiting {wait_time:.2f}s before retry...")
                await asyncio.sleep(wait_time)

        logger.error(f"Failed after {self.max_retries} attempts: {last_error}")
        return None

    async def get(self, path: str = "/", **kwargs) -> Optional[httpx.Response]:
        """GET request"""
        return await self.request(path, method="GET", **kwargs)

    async def post(
        self,
        path: str = "/",
        json: Optional[Dict] = None,
        **kwargs
    ) -> Optional[httpx.Response]:
        """POST request"""
        return await self.request(path, method="POST", json=json, **kwargs)

    async def put(
        self,
        path: str = "/",
        json: Optional[Dict] = None,
        **kwargs
    ) -> Optional[httpx.Response]:
        """PUT request"""
        return await self.request(path, method="PUT", json=json, **kwargs)

    async def delete(self, path: str = "/", **kwargs) -> Optional[httpx.Response]:
        """DELETE request"""
        return await self.request(path, method="DELETE", **kwargs)

    async def health_check(self, path: str = "/health") -> bool:
        """Check service health"""
        try:
            response = await self.get(path)
            return response is not None and response.status_code == 200
        except Exception:
            return False

    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()

    def get_stats(self) -> Dict[str, Any]:
        """Get load balancer statistics"""
        healthy = sum(1 for inst in self.instances if inst.get("healthy", True))
        total = len(self.instances)

        return {
            "total_instances": total,
            "healthy_instances": healthy,
            "unhealthy_instances": total - healthy,
            "strategy": self.strategy,
            "instances": [
                {
                    "url": inst["url"],
                    "healthy": inst.get("healthy", True),
                    "failed_attempts": inst.get("failed_attempts", 0),
                    "weight": inst.get("weight", 1.0)
                }
                for inst in self.instances
            ]
        }


class MultiServiceClient:
    """Client for calling multiple microservices"""

    def __init__(self):
        self.clients: Dict[str, ServiceClient] = {}

    def register_service(
        self,
        service_name: str,
        instances: List[Dict[str, Any]],
        strategy: str = "round_robin"
    ) -> ServiceClient:
        """Register a service"""
        client = ServiceClient(service_name, strategy=strategy)
        self._loop = asyncio.new_event_loop()

        async def setup():
            for instance in instances:
                await client.add_instance(
                    instance["host"],
                    instance["port"],
                    instance.get("weight", 1.0)
                )

        self._loop.run_until_complete(setup())
        self.clients[service_name] = client
        return client

    def get_client(self, service_name: str) -> Optional[ServiceClient]:
        """Get client for a service"""
        return self.clients.get(service_name)

    async def call_service(
        self,
        service_name: str,
        path: str = "/",
        method: str = "GET",
        **kwargs
    ) -> Optional[httpx.Response]:
        """Call a registered service"""
        client = self.get_client(service_name)

        if not client:
            logger.error(f"Service {service_name} not registered")
            return None

        return await client.request(path, method=method, **kwargs)

    async def close_all(self):
        """Close all clients"""
        for client in self.clients.values():
            await client.close()


# Demo and testing
async def demo():
    """Demonstrate client-side load balancing"""

    print("=== Client-Side Load Balancing Demo ===\n")

    # Create service client
    user_client = ServiceClient("user-service", strategy="round_robin")

    # Add instances
    await user_client.add_instance("localhost", 8001, weight=1.0)
    await user_client.add_instance("localhost", 8002, weight=1.0)
    await user_client.add_instance("localhost", 8003, weight=2.0)

    print("Registered instances:")
    for instance in user_client.instances:
        print(f"  - {instance['url']} (weight: {instance.get('weight', 1.0)})")

    # Simulate requests
    print("\nSimulating requests with round-robin:")
    for i in range(6):
        selected = user_client._select_instance()
        if selected:
            print(f"  Request {i+1}: {selected['url']}")

    # Test with weighted round-robin
    print("\nSwitching to weighted round-robin:")
    user_client.strategy = "weighted_round_robin"
    user_client.current_index = 0

    for i in range(6):
        selected = user_client._select_instance()
        if selected:
            print(f"  Request {i+1}: {selected['url']}")

    # Get stats
    print("\nLoad Balancer Stats:")
    stats = user_client.get_stats()
    print(f"  Total Instances: {stats['total_instances']}")
    print(f"  Healthy: {stats['healthy_instances']}")
    print(f"  Strategy: {stats['strategy']}")

    # Simulate instance failure
    print("\nSimulating instance failure:")
    user_client.instances[0]["healthy"] = False
    user_client.instances[0]["failed_attempts"] = 3

    stats = user_client.get_stats()
    print(f"  Healthy Instances: {stats['healthy_instances']}")
    print(f"  Unhealthy Instances: {stats['unhealthy_instances']}")

    await user_client.close()


if __name__ == "__main__":
    asyncio.run(demo())
