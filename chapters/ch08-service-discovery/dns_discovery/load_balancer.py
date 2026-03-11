"""
Load Balancing Strategies for Service Discovery

This module implements multiple load balancing strategies:
- Round-robin
- Weighted round-robin
- Least connections
- Random
- IP hash
"""

import random
import time
import logging
from typing import List, Dict, Optional
from enum import Enum
from dataclasses import dataclass, field
import hashlib
import asyncio

import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LoadBalancingStrategy(Enum):
    """Available load balancing strategies"""
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_CONNECTIONS = "least_connections"
    RANDOM = "random"
    IP_HASH = "ip_hash"


@dataclass
class LoadBalancerStats:
    """Statistics for a service instance"""
    instance_id: str
    request_count: int = 0
    active_connections: int = 0
    total_response_time: float = 0.0
    error_count: int = 0
    weight: float = 1.0

    @property
    def avg_response_time(self) -> float:
        """Calculate average response time"""
        if self.request_count == 0:
            return 0.0
        return self.total_response_time / self.request_count

    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.request_count == 0:
            return 1.0
        return (self.request_count - self.error_count) / self.request_count


class RoundRobinBalancer:
    """Round-robin load balancer"""

    def __init__(self):
        self.current_index = 0

    def select(self, instances: List) -> Optional[any]:
        """Select next instance in round-robin fashion"""
        if not instances:
            return None

        selected = instances[self.current_index % len(instances)]
        self.current_index += 1

        return selected


class WeightedRoundRobinBalancer:
    """Weighted round-robin load balancer"""

    def __init__(self):
        self.current_index = 0
        self.current_weight = 0

    def select(self, instances: List, weights: Optional[Dict[str, float]] = None) -> Optional[any]:
        """Select next instance based on weights"""
        if not instances:
            return None

        # Default weights
        if weights is None:
            weights = {getattr(inst, 'instance_id', str(i)): 1.0
                      for i, inst in enumerate(instances)}

        # Get total weight
        total_weight = sum(
            weights.get(getattr(inst, 'instance_id', str(i)), 1.0)
            for i, inst in enumerate(instances)
        )

        if total_weight == 0:
            return random.choice(instances)

        # Distribute requests based on weights
        selected = None
        for instance in instances:
            instance_id = getattr(instance, 'instance_id', str(instances.index(instance)))
            weight = weights.get(instance_id, 1.0)

            self.current_weight += weight

            if self.current_weight >= total_weight:
                selected = instance
                self.current_weight = 0
                break

        return selected or instances[0]


class LeastConnectionsBalancer:
    """Least connections load balancer"""

    def __init__(self):
        self.connection_count: Dict[str, int] = {}

    def select(self, instances: List) -> Optional[any]:
        """Select instance with least active connections"""
        if not instances:
            return None

        # Find instance with minimum connections
        min_connections = float('inf')
        selected = None

        for instance in instances:
            instance_id = getattr(instance, 'instance_id', id(instance))
            connections = self.connection_count.get(instance_id, 0)

            if connections < min_connections:
                min_connections = connections
                selected = instance

        return selected

    def add_connection(self, instance_id: str):
        """Increment connection count"""
        self.connection_count[instance_id] = self.connection_count.get(instance_id, 0) + 1

    def remove_connection(self, instance_id: str):
        """Decrement connection count"""
        current = self.connection_count.get(instance_id, 0)
        self.connection_count[instance_id] = max(0, current - 1)


class RandomBalancer:
    """Random load balancer"""

    @staticmethod
    def select(instances: List) -> Optional[any]:
        """Select random instance"""
        if not instances:
            return None
        return random.choice(instances)


class IPHashBalancer:
    """IP hash load balancer for session persistence"""

    @staticmethod
    def select(instances: List, client_ip: str) -> Optional[any]:
        """Select instance based on client IP hash"""
        if not instances:
            return None

        # Hash the IP to get consistent instance selection
        hash_value = int(hashlib.md5(client_ip.encode()).hexdigest(), 16)
        index = hash_value % len(instances)

        return instances[index]


class LoadBalancer:
    """Main load balancer with multiple strategies"""

    def __init__(self, strategy: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN):
        self.strategy = strategy
        self.stats: Dict[str, LoadBalancerStats] = {}

        # Initialize strategy-specific balancers
        if strategy == LoadBalancingStrategy.ROUND_ROBIN:
            self._balancer = RoundRobinBalancer()
        elif strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            self._balancer = WeightedRoundRobinBalancer()
        elif strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            self._balancer = LeastConnectionsBalancer()
        elif strategy == LoadBalancingStrategy.RANDOM:
            self._balancer = RandomBalancer()
        elif strategy == LoadBalancingStrategy.IP_HASH:
            self._balancer = IPHashBalancer()
        else:
            self._balancer = RoundRobinBalancer()

    def select(
        self,
        instances: List,
        weights: Optional[Dict[str, float]] = None,
        client_ip: Optional[str] = None
    ) -> Optional[any]:
        """Select instance based on configured strategy"""

        if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._balancer.select(instances)
        elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            return self._balancer.select(instances, weights)
        elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._balancer.select(instances)
        elif self.strategy == LoadBalancingStrategy.RANDOM:
            return self._balancer.select(instances)
        elif self.strategy == LoadBalancingStrategy.IP_HASH:
            if not client_ip:
                client_ip = "default"
            return self._balancer.select(instances, client_ip)

        return instances[0] if instances else None

    async def call_service(
        self,
        instances: List,
        path: str = "/",
        method: str = "GET",
        weights: Optional[Dict[str, float]] = None,
        client_ip: Optional[str] = None,
        **kwargs
    ) -> Optional[httpx.Response]:
        """Call service with load balancing"""

        # Select instance
        instance = self.select(instances, weights, client_ip)

        if not instance:
            logger.error("No instances available")
            return None

        instance_id = getattr(instance, 'instance_id', str(instance))

        # Initialize stats if needed
        if instance_id not in self.stats:
            self.stats[instance_id] = LoadBalancerStats(instance_id=instance_id)

        # Track connection
        if isinstance(self._balancer, LeastConnectionsBalancer):
            self._balancer.add_connection(instance_id)

        # Make request
        url = f"{getattr(instance, 'get_url', lambda: str(instance))()}{path}"
        stats = self.stats[instance_id]

        try:
            start_time = time.time()
            stats.active_connections += 1

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    **kwargs
                )

            duration = time.time() - start_time
            stats.total_response_time += duration
            stats.request_count += 1

            logger.info(
                f"Request to {instance_id}: {response.status_code} "
                f"({duration:.3f}s)"
            )

            return response

        except Exception as e:
            stats.error_count += 1
            logger.error(f"Error calling {instance_id}: {e}")
            return None

        finally:
            stats.active_connections -= 1
            if isinstance(self._balancer, LeastConnectionsBalancer):
                self._balancer.remove_connection(instance_id)

    def get_stats(self) -> Dict[str, LoadBalancerStats]:
        """Get statistics for all instances"""
        return self.stats.copy()

    def get_instance_stats(self, instance_id: str) -> Optional[LoadBalancerStats]:
        """Get statistics for specific instance"""
        return self.stats.get(instance_id)

    def print_stats(self):
        """Print statistics"""
        print("\n=== Load Balancer Statistics ===")
        for instance_id, stats in self.stats.items():
            print(f"\n{instance_id}:")
            print(f"  Requests: {stats.request_count}")
            print(f"  Errors: {stats.error_count}")
            print(f"  Success Rate: {stats.success_rate:.2%}")
            print(f"  Avg Response Time: {stats.avg_response_time:.3f}s")
            print(f"  Active Connections: {stats.active_connections}")


# Demo and testing
if __name__ == "__main__":
    from dataclasses import dataclass as dc

    @dc
    class MockInstance:
        instance_id: str
        host: str
        port: int

        def get_url(self):
            return f"http://{self.host}:{self.port}"

    # Create mock instances
    instances = [
        MockInstance("inst-1", "localhost", 8001),
        MockInstance("inst-2", "localhost", 8002),
        MockInstance("inst-3", "localhost", 8003)
    ]

    print("=== Round Robin ===")
    rr_balancer = LoadBalancer(LoadBalancingStrategy.ROUND_ROBIN)
    for i in range(6):
        selected = rr_balancer.select(instances)
        print(f"Selection {i+1}: {selected.instance_id}")

    print("\n=== Random ===")
    rand_balancer = LoadBalancer(LoadBalancingStrategy.RANDOM)
    for i in range(6):
        selected = rand_balancer.select(instances)
        print(f"Selection {i+1}: {selected.instance_id}")

    print("\n=== IP Hash ===")
    ip_balancer = LoadBalancer(LoadBalancingStrategy.IP_HASH)
    for ip in ["192.168.1.1", "192.168.1.2", "192.168.1.1"]:
        selected = ip_balancer.select(instances, client_ip=ip)
        print(f"IP {ip}: {selected.instance_id}")

    print("\n=== Least Connections ===")
    lc_balancer = LoadBalancer(LoadBalancingStrategy.LEAST_CONNECTIONS)
    # Simulate connections
    lc_balancer._balancer.connection_count = {"inst-1": 5, "inst-2": 2, "inst-3": 8}
    selected = lc_balancer.select(instances)
    print(f"Selected (least connections): {selected.instance_id}")
