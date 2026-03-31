"""Chaos engineering: Random pod killer."""

import argparse
import asyncio
import logging
import random
from kubernetes import client, config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class PodKiller:
    """Randomly kills pods in a Kubernetes namespace."""

    def __init__(self, namespace: str = "default"):
        """Initialize pod killer."""
        self.namespace = namespace
        config.load_incluster_config()
        self.v1 = client.CoreV1Api()

    def list_pods(self) -> list:
        """List all pods in namespace."""
        try:
            pods = self.v1.list_namespaced_pod(self.namespace)
            return [
                pod
                for pod in pods.items
                if pod.status.phase == "Running"
                and pod.metadata.name.startswith(
                    (
                        "user-service",
                        "product-service",
                        "order-service",
                        "payment-service",
                        "notification-service",
                    )
                )
            ]
        except Exception as e:
            logger.error(f"Failed to list pods: {e}")
            return []

    def kill_pod(self, pod_name: str) -> bool:
        """Kill a specific pod."""
        try:
            self.v1.delete_namespaced_pod(
                pod_name,
                self.namespace,
                grace_period_seconds=0,
            )
            logger.info(f"Killed pod: {pod_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to kill pod {pod_name}: {e}")
            return False

    def kill_random_pod(self) -> bool:
        """Kill a random pod."""
        pods = self.list_pods()
        if not pods:
            logger.warning("No pods found to kill")
            return False

        pod = random.choice(pods)
        logger.info(f"Randomly selected pod: {pod.metadata.name}")
        return self.kill_pod(pod.metadata.name)

    async def run_chaos(self, interval: int = 30, duration: int = 600):
        """
        Run chaos engineering for specified duration.

        Args:
            interval: Seconds between pod kills
            duration: Total duration in seconds
        """
        logger.info(f"Starting chaos engineering for {duration}s, killing pods every {interval}s")
        start_time = asyncio.get_event_loop().time()

        while True:
            current_time = asyncio.get_event_loop().time()
            if current_time - start_time > duration:
                logger.info("Chaos engineering duration complete")
                break

            logger.info("Attempting to kill a random pod...")
            self.kill_random_pod()

            await asyncio.sleep(interval)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Kubernetes pod killer for chaos engineering")
    parser.add_argument(
        "--namespace",
        default="microservices",
        help="Kubernetes namespace (default: microservices)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Seconds between pod kills (default: 30)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=600,
        help="Total duration in seconds (default: 600)",
    )

    args = parser.parse_args()

    killer = PodKiller(namespace=args.namespace)
    try:
        asyncio.run(killer.run_chaos(interval=args.interval, duration=args.duration))
    except KeyboardInterrupt:
        logger.info("Chaos engineering interrupted by user")


if __name__ == "__main__":
    main()
