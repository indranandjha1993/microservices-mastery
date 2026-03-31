"""Chaos engineering: Network delay injection using tc (traffic control)."""

import argparse
import asyncio
import logging
import subprocess
from kubernetes import client, config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class NetworkDelayInjector:
    """Injects network delay into pods using tc (traffic control)."""

    def __init__(self, namespace: str = "default"):
        """Initialize network delay injector."""
        self.namespace = namespace
        config.load_incluster_config()
        self.v1 = client.CoreV1Api()

    def list_service_pods(self, service_prefix: str) -> list:
        """List pods for a service."""
        try:
            pods = self.v1.list_namespaced_pod(self.namespace)
            return [
                pod
                for pod in pods.items
                if pod.status.phase == "Running" and service_prefix in pod.metadata.name
            ]
        except Exception as e:
            logger.error(f"Failed to list pods: {e}")
            return []

    def inject_delay_in_pod(
        self, pod_name: str, delay_ms: int, interface: str = "eth0"
    ) -> bool:
        """
        Inject network delay in a pod using kubectl exec.

        Args:
            pod_name: Pod name
            delay_ms: Delay in milliseconds
            interface: Network interface (default: eth0)

        Returns:
            True if successful
        """
        try:
            # Add delay using tc
            cmd = [
                "kubectl",
                "exec",
                "-n",
                self.namespace,
                pod_name,
                "--",
                "sh",
                "-c",
                f"tc qdisc add dev {interface} root netem delay {delay_ms}ms",
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"Injected {delay_ms}ms delay in pod {pod_name}")
                return True
            else:
                logger.error(f"Failed to inject delay in {pod_name}: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Exception injecting delay: {e}")
            return False

    def remove_delay_from_pod(self, pod_name: str, interface: str = "eth0") -> bool:
        """
        Remove network delay from a pod.

        Args:
            pod_name: Pod name
            interface: Network interface (default: eth0)

        Returns:
            True if successful
        """
        try:
            # Remove delay using tc
            cmd = [
                "kubectl",
                "exec",
                "-n",
                self.namespace,
                pod_name,
                "--",
                "sh",
                "-c",
                f"tc qdisc del dev {interface} root",
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"Removed delay from pod {pod_name}")
                return True
            else:
                logger.warning(f"Could not remove delay from {pod_name}: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Exception removing delay: {e}")
            return False

    def inject_delay_to_service(self, service_prefix: str, delay_ms: int) -> bool:
        """Inject delay to all pods of a service."""
        pods = self.list_service_pods(service_prefix)
        if not pods:
            logger.warning(f"No pods found for service {service_prefix}")
            return False

        success_count = 0
        for pod in pods:
            if self.inject_delay_in_pod(pod.metadata.name, delay_ms):
                success_count += 1

        logger.info(f"Injected delay to {success_count}/{len(pods)} pods")
        return success_count > 0

    def remove_delay_from_service(self, service_prefix: str) -> bool:
        """Remove delay from all pods of a service."""
        pods = self.list_service_pods(service_prefix)
        if not pods:
            logger.warning(f"No pods found for service {service_prefix}")
            return False

        success_count = 0
        for pod in pods:
            if self.remove_delay_from_pod(pod.metadata.name):
                success_count += 1

        logger.info(f"Removed delay from {success_count}/{len(pods)} pods")
        return success_count > 0

    async def run_chaos(
        self, service_prefix: str, delay_ms: int, duration: int = 300
    ):
        """
        Run chaos engineering for specified duration.

        Args:
            service_prefix: Service name prefix
            delay_ms: Delay to inject in milliseconds
            duration: Total duration in seconds
        """
        logger.info(
            f"Starting network delay injection ({delay_ms}ms) "
            f"for {service_prefix} for {duration}s"
        )

        # Inject delay
        self.inject_delay_to_service(service_prefix, delay_ms)

        # Wait for duration
        await asyncio.sleep(duration)

        # Remove delay
        logger.info("Removing network delay...")
        self.remove_delay_from_service(service_prefix)

        logger.info("Network delay injection complete")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Network delay injection for chaos engineering"
    )
    parser.add_argument(
        "--namespace",
        default="microservices",
        help="Kubernetes namespace (default: microservices)",
    )
    parser.add_argument(
        "--service",
        default="order-service",
        help="Service name prefix (default: order-service)",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=500,
        help="Network delay in milliseconds (default: 500)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=300,
        help="Total duration in seconds (default: 300)",
    )

    args = parser.parse_args()

    injector = NetworkDelayInjector(namespace=args.namespace)
    try:
        asyncio.run(
            injector.run_chaos(
                service_prefix=args.service,
                delay_ms=args.delay,
                duration=args.duration,
            )
        )
    except KeyboardInterrupt:
        logger.info("Network delay injection interrupted by user")
        injector.remove_delay_from_service(args.service)


if __name__ == "__main__":
    main()
