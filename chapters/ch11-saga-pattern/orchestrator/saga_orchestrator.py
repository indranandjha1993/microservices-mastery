"""
Saga Orchestrator - Distributed Transaction Management

This module implements the saga orchestrator pattern where a central
coordinator manages the workflow across multiple services.
"""

import asyncio
import logging
from typing import Dict, Any, Callable, Optional, List
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timezone
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SagaStatus(Enum):
    """Status of a saga"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    COMPENSATING = "compensating"


class StepStatus(Enum):
    """Status of a saga step"""
    PENDING = "pending"
    EXECUTING = "executing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"


@dataclass
class SagaStep:
    """Definition of a saga step"""
    name: str
    action: Callable
    compensation: Callable
    timeout: float = 30.0
    max_retries: int = 3


@dataclass
class StepExecution:
    """Execution record of a saga step"""
    step_name: str
    status: StepStatus
    result: Optional[Any] = None
    error: Optional[str] = None
    attempts: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class SagaInstance:
    """Represents a saga execution instance"""
    saga_id: str
    saga_type: str
    status: SagaStatus
    context: Dict[str, Any]
    steps: List[StepExecution]
    created_at: datetime
    updated_at: datetime
    failed_step: Optional[str] = None
    error_message: Optional[str] = None


class SagaOrchestrator:
    """Orchestrates distributed transactions"""

    def __init__(self):
        self.sagas: Dict[str, SagaInstance] = {}
        self.saga_definitions: Dict[str, List[SagaStep]] = {}

    def define_saga(self, saga_type: str, steps: List[SagaStep]):
        """Define a saga workflow"""
        self.saga_definitions[saga_type] = steps
        logger.info(f"Saga defined: {saga_type} ({len(steps)} steps)")

    async def start_saga(
        self,
        saga_type: str,
        context: Dict[str, Any]
    ) -> SagaInstance:
        """Start a new saga"""

        if saga_type not in self.saga_definitions:
            raise ValueError(f"Unknown saga type: {saga_type}")

        saga_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        saga = SagaInstance(
            saga_id=saga_id,
            saga_type=saga_type,
            status=SagaStatus.PENDING,
            context=context,
            steps=[],
            created_at=now,
            updated_at=now
        )

        self.sagas[saga_id] = saga

        logger.info(f"Saga started: {saga_id} ({saga_type})")

        # Execute saga
        await self._execute_saga(saga)

        return saga

    async def _execute_saga(self, saga: SagaInstance):
        """Execute saga steps"""

        steps = self.saga_definitions[saga.saga_type]
        saga.status = SagaStatus.IN_PROGRESS
        saga.updated_at = datetime.now(timezone.utc)

        try:
            for step in steps:
                await self._execute_step(saga, step)

            # All steps succeeded
            saga.status = SagaStatus.SUCCEEDED
            logger.info(f"Saga succeeded: {saga.saga_id}")

        except Exception as e:
            logger.error(f"Saga failed: {saga.saga_id} - {e}")
            saga.status = SagaStatus.FAILED
            saga.error_message = str(e)

            # Compensate
            await self._compensate_saga(saga)

        finally:
            saga.updated_at = datetime.now(timezone.utc)

    async def _execute_step(
        self,
        saga: SagaInstance,
        step: SagaStep
    ):
        """Execute a single step"""

        step_exec = StepExecution(
            step_name=step.name,
            status=StepStatus.PENDING,
            started_at=datetime.now(timezone.utc)
        )

        saga.steps.append(step_exec)

        try:
            step_exec.status = StepStatus.EXECUTING

            # Execute action with retries
            for attempt in range(step.max_retries):
                step_exec.attempts = attempt + 1

                try:
                    logger.info(f"Executing step: {step.name} (attempt {attempt + 1})")

                    # Call step action
                    result = await asyncio.wait_for(
                        self._call_action(step.action, saga.context),
                        timeout=step.timeout
                    )

                    step_exec.result = result
                    step_exec.status = StepStatus.SUCCEEDED
                    logger.info(f"Step succeeded: {step.name}")

                    return

                except asyncio.TimeoutError:
                    logger.warning(f"Step timed out: {step.name} (attempt {attempt + 1})")
                    if attempt == step.max_retries - 1:
                        raise

                    await asyncio.sleep(2 ** attempt)  # Exponential backoff

                except Exception as e:
                    logger.warning(f"Step failed: {step.name} (attempt {attempt + 1}) - {e}")
                    if attempt == step.max_retries - 1:
                        raise

                    await asyncio.sleep(2 ** attempt)

        except Exception as e:
            step_exec.status = StepStatus.FAILED
            step_exec.error = str(e)
            saga.failed_step = step.name

            logger.error(f"Step failed after retries: {step.name}")
            raise

    async def _compensate_saga(self, saga: SagaInstance):
        """Compensate (rollback) completed steps"""

        saga.status = SagaStatus.COMPENSATING
        logger.info(f"Starting compensation for saga: {saga.saga_id}")

        steps = self.saga_definitions[saga.saga_type]

        # Compensate in reverse order
        for i in range(len(saga.steps) - 1, -1, -1):
            step_exec = saga.steps[i]

            if step_exec.status == StepStatus.SUCCEEDED:
                # Find corresponding step definition
                step_def = next((s for s in steps if s.name == step_exec.step_name), None)

                if step_def:
                    step_exec.status = StepStatus.COMPENSATING

                    try:
                        logger.info(f"Compensating step: {step_def.name}")

                        # Call compensation
                        await self._call_action(step_def.compensation, saga.context)

                        step_exec.status = StepStatus.COMPENSATED
                        logger.info(f"Step compensated: {step_def.name}")

                    except Exception as e:
                        logger.error(f"Compensation failed for {step_def.name}: {e}")

    @staticmethod
    async def _call_action(action: Callable, context: Dict[str, Any]) -> Any:
        """Call an action (handles both sync and async)"""

        if asyncio.iscoroutinefunction(action):
            return await action(context)
        else:
            return action(context)

    def get_saga(self, saga_id: str) -> Optional[SagaInstance]:
        """Get saga by ID"""
        return self.sagas.get(saga_id)

    def get_sagas_by_type(self, saga_type: str) -> List[SagaInstance]:
        """Get all sagas of a type"""
        return [s for s in self.sagas.values() if s.saga_type == saga_type]

    def get_stats(self) -> Dict[str, Any]:
        """Get saga statistics"""

        total = len(self.sagas)
        succeeded = sum(1 for s in self.sagas.values() if s.status == SagaStatus.SUCCEEDED)
        failed = sum(1 for s in self.sagas.values() if s.status == SagaStatus.FAILED)

        return {
            "total_sagas": total,
            "succeeded": succeeded,
            "failed": failed,
            "success_rate": f"{(succeeded/total*100):.1f}%" if total > 0 else "N/A"
        }


# Demo usage
async def demo():
    """Demonstrate saga orchestrator"""

    print("=== Saga Orchestrator Demo ===\n")

    orchestrator = SagaOrchestrator()

    # Define order saga steps
    async def create_order(context):
        print(f"  Creating order for user {context.get('user_id')}")
        context['order_id'] = "order-123"
        return {"order_id": "order-123"}

    async def compensate_order(context):
        print(f"  Cancelling order {context.get('order_id')}")

    async def reserve_inventory(context):
        print(f"  Reserving inventory for order {context.get('order_id')}")
        return {"reserved": True}

    async def compensate_inventory(context):
        print(f"  Releasing inventory for order {context.get('order_id')}")

    async def process_payment(context):
        print(f"  Processing payment of ${context.get('amount')}")
        return {"transaction_id": "txn-456"}

    async def compensate_payment(context):
        print(f"  Refunding payment for order {context.get('order_id')}")

    # Define saga
    order_saga_steps = [
        SagaStep("CreateOrder", create_order, compensate_order),
        SagaStep("ReserveInventory", reserve_inventory, compensate_inventory),
        SagaStep("ProcessPayment", process_payment, compensate_payment),
    ]

    orchestrator.define_saga("OrderSaga", order_saga_steps)

    # Start saga
    print("Starting Order Saga:\n")

    context = {
        "user_id": "user-123",
        "amount": 299.99,
        "items": [{"product_id": "prod-1", "quantity": 2}]
    }

    saga = await orchestrator.start_saga("OrderSaga", context)

    # Display results
    print(f"\nSaga Status: {saga.status.value}")
    print(f"Steps executed: {len(saga.steps)}")

    for step in saga.steps:
        print(f"  - {step.step_name}: {step.status.value}")

    # Statistics
    stats = orchestrator.get_stats()
    print(f"\nStatistics:")
    print(f"  Success Rate: {stats['success_rate']}")


if __name__ == "__main__":
    asyncio.run(demo())
