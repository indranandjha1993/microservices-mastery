"""
Simple In-Memory Service Registry

This module demonstrates a basic service registry pattern
that can be used for service discovery without external dependencies.
"""

import time
import logging
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from threading import RLock
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """Service instance status"""
    UP = "UP"
    DOWN = "DOWN"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


@dataclass
class ServiceInstance:
    """Represents a registered service instance"""
    service_name: str
    instance_id: str
    host: str
    port: int
    status: ServiceStatus = ServiceStatus.UP
    metadata: Dict[str, str] = field(default_factory=dict)
    registration_time: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)

    def get_url(self) -> str:
        """Get service URL"""
        return f"http://{self.host}:{self.port}"

    def is_healthy(self, heartbeat_timeout: float = 30.0) -> bool:
        """Check if instance is healthy based on heartbeat"""
        if self.status != ServiceStatus.UP:
            return False

        elapsed = time.time() - self.last_heartbeat
        return elapsed < heartbeat_timeout

    def update_heartbeat(self):
        """Update last heartbeat time"""
        self.last_heartbeat = time.time()


class ServiceRegistry:
    """
    In-memory service registry for microservices discovery.

    Features:
    - Service registration and deregistration
    - Instance status tracking
    - Health checking via heartbeats
    - Metadata storage
    - Thread-safe operations
    """

    def __init__(self, heartbeat_timeout: float = 30.0):
        self.services: Dict[str, List[ServiceInstance]] = {}
        self.heartbeat_timeout = heartbeat_timeout
        self._lock = RLock()
        self._health_check_thread: Optional[threading.Thread] = None
        self._running = False

    def start_health_check(self, interval: float = 10.0):
        """Start background health checking thread"""
        if self._running:
            logger.warning("Health check thread is already running")
            return

        self._running = True
        self._health_check_thread = threading.Thread(
            target=self._health_check_loop,
            args=(interval,),
            daemon=True
        )
        self._health_check_thread.start()
        logger.info("Health check thread started")

    def stop_health_check(self):
        """Stop health checking thread"""
        self._running = False
        if self._health_check_thread:
            self._health_check_thread.join(timeout=5)
            logger.info("Health check thread stopped")

    def _health_check_loop(self, interval: float):
        """Background health checking loop"""
        while self._running:
            try:
                self._remove_unhealthy_instances()
                time.sleep(interval)
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")

    def register(
        self,
        service_name: str,
        instance_id: str,
        host: str,
        port: int,
        metadata: Optional[Dict[str, str]] = None
    ) -> ServiceInstance:
        """Register a new service instance"""

        with self._lock:
            if service_name not in self.services:
                self.services[service_name] = []

            instance = ServiceInstance(
                service_name=service_name,
                instance_id=instance_id,
                host=host,
                port=port,
                metadata=metadata or {}
            )

            # Check for duplicate
            for existing in self.services[service_name]:
                if existing.instance_id == instance_id:
                    logger.warning(f"Instance {instance_id} already registered, updating")
                    existing.update_heartbeat()
                    return existing

            self.services[service_name].append(instance)
            logger.info(
                f"Registered {service_name}/{instance_id} at {host}:{port}"
            )

            return instance

    def deregister(self, service_name: str, instance_id: str) -> bool:
        """Deregister a service instance"""

        with self._lock:
            if service_name not in self.services:
                logger.warning(f"Service {service_name} not found")
                return False

            instances = self.services[service_name]

            for i, instance in enumerate(instances):
                if instance.instance_id == instance_id:
                    instances.pop(i)
                    logger.info(f"Deregistered {service_name}/{instance_id}")

                    # Remove service if no more instances
                    if not instances:
                        del self.services[service_name]

                    return True

            logger.warning(
                f"Instance {instance_id} not found in service {service_name}"
            )
            return False

    def heartbeat(self, service_name: str, instance_id: str) -> bool:
        """Update heartbeat for an instance"""

        with self._lock:
            if service_name not in self.services:
                return False

            for instance in self.services[service_name]:
                if instance.instance_id == instance_id:
                    instance.update_heartbeat()
                    return True

        return False

    def set_status(
        self,
        service_name: str,
        instance_id: str,
        status: ServiceStatus
    ) -> bool:
        """Set the status of an instance"""

        with self._lock:
            if service_name not in self.services:
                return False

            for instance in self.services[service_name]:
                if instance.instance_id == instance_id:
                    instance.status = status
                    logger.info(
                        f"Set {service_name}/{instance_id} status to {status.value}"
                    )
                    return True

        return False

    def discover(
        self,
        service_name: str,
        healthy_only: bool = True
    ) -> List[ServiceInstance]:
        """Discover instances of a service"""

        with self._lock:
            if service_name not in self.services:
                return []

            instances = self.services[service_name]

            if healthy_only:
                return [
                    inst for inst in instances
                    if inst.is_healthy(self.heartbeat_timeout)
                ]

            return instances.copy()

    def discover_by_metadata(
        self,
        metadata_key: str,
        metadata_value: str,
        healthy_only: bool = True
    ) -> List[ServiceInstance]:
        """Discover instances by metadata"""

        with self._lock:
            results = []

            for service_name, instances in self.services.items():
                for instance in instances:
                    if instance.metadata.get(metadata_key) == metadata_value:
                        if not healthy_only or instance.is_healthy(self.heartbeat_timeout):
                            results.append(instance)

            return results

    def get_service_instances(
        self,
        service_name: str
    ) -> List[ServiceInstance]:
        """Get all instances of a service (including unhealthy)"""

        with self._lock:
            return self.services.get(service_name, []).copy()

    def list_services(self) -> Dict[str, int]:
        """List all registered services and their instance counts"""

        with self._lock:
            return {
                name: len(instances)
                for name, instances in self.services.items()
            }

    def list_all_instances(self) -> List[ServiceInstance]:
        """List all registered instances across all services"""

        with self._lock:
            instances = []
            for service_instances in self.services.values():
                instances.extend(service_instances)
            return instances

    def _remove_unhealthy_instances(self):
        """Remove instances that have not sent heartbeat"""

        with self._lock:
            for service_name in list(self.services.keys()):
                instances = self.services[service_name]

                # Keep only healthy instances
                healthy = [
                    inst for inst in instances
                    if inst.is_healthy(self.heartbeat_timeout)
                ]

                if len(healthy) < len(instances):
                    removed = len(instances) - len(healthy)
                    logger.info(
                        f"Removed {removed} unhealthy instances from {service_name}"
                    )

                if healthy:
                    self.services[service_name] = healthy
                else:
                    del self.services[service_name]

    def clear(self):
        """Clear all registrations"""

        with self._lock:
            self.services.clear()
            logger.info("Cleared all service registrations")


# Global registry instance
_registry: Optional[ServiceRegistry] = None


def get_registry() -> ServiceRegistry:
    """Get or create the global service registry"""
    global _registry

    if _registry is None:
        _registry = ServiceRegistry()
        _registry.start_health_check()

    return _registry


# Demo and testing
if __name__ == "__main__":
    registry = ServiceRegistry()

    # Register services
    user1 = registry.register("user-service", "user-1", "localhost", 8001)
    user2 = registry.register("user-service", "user-2", "localhost", 8002)
    product1 = registry.register("product-service", "product-1", "localhost", 9001)

    # Add metadata
    user1.metadata["version"] = "1.0"
    user1.metadata["region"] = "us-east"

    print("\n=== Registered Services ===")
    for service_name, count in registry.list_services().items():
        print(f"{service_name}: {count} instances")

    print("\n=== Discover User Service ===")
    instances = registry.discover("user-service")
    for instance in instances:
        print(f"  {instance.instance_id}: {instance.get_url()}")

    print("\n=== Simulating Heartbeats ===")
    registry.heartbeat("user-service", "user-1")
    print("Sent heartbeat for user-1")

    # Simulate unhealthy instance
    print("\n=== Simulating Unhealthy Instance ===")
    user2.last_heartbeat = time.time() - 40  # Beyond timeout
    registry.set_status("user-service", "user-2", ServiceStatus.DOWN)

    print("\nHealthy instances:")
    for instance in registry.discover("user-service", healthy_only=True):
        print(f"  {instance.instance_id}: {instance.status.value}")

    print("\nAll instances:")
    for instance in registry.discover("user-service", healthy_only=False):
        print(f"  {instance.instance_id}: {instance.status.value}")
