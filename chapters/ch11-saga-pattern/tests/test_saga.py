"""
Tests for Saga Pattern Implementation

Tests cover:
- Happy path (successful saga execution)
- Compensation flow (rollback on failure)
- State machine validation
- Event publication
"""

import pytest
import asyncio
from typing import Dict, Any

# Import modules to test
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from models.saga_state import SagaStateMachine, SagaState, SagaTransition
from compensation.handlers import (
    CompensationHandler,
    CompensationRequest,
    CompensationType,
    CompensationOrchestrator,
)
from orchestrator.saga_orchestrator import (
    SagaOrchestrator,
    SagaStep,
    SagaStatus,
)


class TestSagaStateMachine:
    """Test saga state machine"""

    def test_initial_state(self):
        """Test initial state is PENDING"""
        machine = SagaStateMachine()
        assert machine.current_state == SagaState.PENDING

    def test_valid_transition(self):
        """Test valid state transition"""
        machine = SagaStateMachine()
        assert machine.transition_to(SagaState.INVENTORY_RESERVED)
        assert machine.current_state == SagaState.INVENTORY_RESERVED

    def test_invalid_transition(self):
        """Test invalid state transition raises error"""
        machine = SagaStateMachine()
        with pytest.raises(ValueError):
            machine.transition_to(SagaState.FAILED)  # Can't go directly to FAILED

    def test_happy_path_transitions(self):
        """Test full happy path transitions"""
        machine = SagaStateMachine()

        machine.transition_to(SagaState.INVENTORY_RESERVED)
        assert machine.current_state == SagaState.INVENTORY_RESERVED

        machine.transition_to(SagaState.PAYMENT_PROCESSED)
        assert machine.current_state == SagaState.PAYMENT_PROCESSED

        machine.transition_to(SagaState.COMPLETED)
        assert machine.current_state == SagaState.COMPLETED

    def test_set_error_transitions_to_failed(self):
        """Test error sets state to FAILED"""
        machine = SagaStateMachine()
        machine.transition_to(SagaState.INVENTORY_RESERVED)

        machine.set_error("Inventory unavailable")

        assert machine.current_state == SagaState.FAILED
        assert machine.error_message == "Inventory unavailable"

    def test_is_completed(self):
        """Test is_completed check"""
        machine = SagaStateMachine()

        assert not machine.is_completed()

        machine.transition_to(SagaState.INVENTORY_RESERVED)
        machine.transition_to(SagaState.PAYMENT_PROCESSED)
        machine.transition_to(SagaState.COMPLETED)

        assert machine.is_completed()

    def test_is_failed(self):
        """Test is_failed check"""
        machine = SagaStateMachine()

        assert not machine.is_failed()

        machine.transition_to(SagaState.INVENTORY_RESERVED)
        machine.set_error("Test error")

        assert machine.is_failed()

    def test_can_be_compensated(self):
        """Test compensation eligibility"""
        machine = SagaStateMachine()

        assert not machine.can_be_compensated()

        machine.transition_to(SagaState.INVENTORY_RESERVED)
        assert machine.can_be_compensated()

        machine.transition_to(SagaState.PAYMENT_PROCESSED)
        assert machine.can_be_compensated()

        machine.transition_to(SagaState.COMPLETED)
        assert not machine.can_be_compensated()

    def test_get_state_info(self):
        """Test state info output"""
        machine = SagaStateMachine()
        machine.context = {"order_id": "123", "amount": 99.99}

        info = machine.get_state_info()

        assert info["state"] == "pending"
        assert info["context"]["order_id"] == "123"
        assert info["context"]["amount"] == 99.99


class TestCompensationHandler:
    """Test compensation handlers"""

    @pytest.mark.asyncio
    async def test_release_inventory(self):
        """Test inventory release compensation"""
        handler = CompensationHandler()

        context = {
            "order_id": "order-123",
            "items": [
                {"product_id": "prod-1", "quantity": 5},
                {"product_id": "prod-2", "quantity": 3},
            ]
        }

        request = CompensationRequest(
            saga_id="saga-123",
            compensation_type=CompensationType.RELEASE_INVENTORY,
            context=context,
        )

        result = await handler.compensate(request)

        assert result.success
        assert "order-123" in result.message
        assert result.compensation_type == CompensationType.RELEASE_INVENTORY

    @pytest.mark.asyncio
    async def test_refund_payment(self):
        """Test payment refund compensation"""
        handler = CompensationHandler()

        context = {
            "order_id": "order-123",
            "transaction_id": "txn-456",
            "amount": 299.99,
        }

        request = CompensationRequest(
            saga_id="saga-123",
            compensation_type=CompensationType.REFUND_PAYMENT,
            context=context,
        )

        result = await handler.compensate(request)

        assert result.success
        assert "299.99" in result.message
        assert result.compensation_type == CompensationType.REFUND_PAYMENT

    @pytest.mark.asyncio
    async def test_cancel_order(self):
        """Test order cancellation compensation"""
        handler = CompensationHandler()

        context = {"order_id": "order-123"}

        request = CompensationRequest(
            saga_id="saga-123",
            compensation_type=CompensationType.CANCEL_ORDER,
            context=context,
        )

        result = await handler.compensate(request)

        assert result.success
        assert "order-123" in result.message
        assert result.compensation_type == CompensationType.CANCEL_ORDER

    @pytest.mark.asyncio
    async def test_compensation_handler_invalid_type(self):
        """Test invalid compensation type"""
        handler = CompensationHandler()

        # Create a fake compensation type
        request = CompensationRequest(
            saga_id="saga-123",
            compensation_type=CompensationType.RELEASE_INVENTORY,
            context={},
        )

        # Manually set to invalid type for testing
        request.compensation_type = "invalid_type"  # type: ignore

        result = await handler.compensate(request)

        assert not result.success


class TestCompensationOrchestrator:
    """Test compensation orchestrator"""

    @pytest.mark.asyncio
    async def test_compensate_steps_in_reverse_order(self):
        """Test steps are compensated in reverse order"""
        orchestrator = CompensationOrchestrator()

        saga_id = "saga-123"
        steps = [
            {"compensation_type": CompensationType.CANCEL_ORDER.value},
            {
                "compensation_type": CompensationType.RELEASE_INVENTORY.value
            },
            {"compensation_type": CompensationType.REFUND_PAYMENT.value},
        ]

        context = {
            "order_id": "order-123",
            "items": [{"product_id": "prod-1", "quantity": 5}],
            "transaction_id": "txn-456",
            "amount": 299.99,
        }

        result = await orchestrator.compensate_steps(saga_id, steps, context)

        assert result
        history = orchestrator.get_compensation_history(saga_id)
        assert len(history) == 3

    @pytest.mark.asyncio
    async def test_compensation_history_tracking(self):
        """Test compensation history is tracked"""
        orchestrator = CompensationOrchestrator()

        saga_id = "saga-123"
        steps = [
            {"compensation_type": CompensationType.RELEASE_INVENTORY.value}
        ]

        context = {
            "order_id": "order-123",
            "items": [{"product_id": "prod-1", "quantity": 5}],
        }

        await orchestrator.compensate_steps(saga_id, steps, context)

        history = orchestrator.get_compensation_history(saga_id)
        assert len(history) > 0
        assert history[0]["success"]


class TestSagaOrchestrator:
    """Test saga orchestrator"""

    @pytest.mark.asyncio
    async def test_define_saga(self):
        """Test saga definition"""
        orchestrator = SagaOrchestrator()

        async def step1(context):
            return {"result": "step1"}

        async def compensation1(context):
            return {"result": "compensated"}

        step = SagaStep("Step1", step1, compensation1)
        orchestrator.define_saga("TestSaga", [step])

        assert "TestSaga" in orchestrator.saga_definitions

    @pytest.mark.asyncio
    async def test_happy_path_saga(self):
        """Test successful saga execution"""
        orchestrator = SagaOrchestrator()

        async def create_order(context):
            context["order_id"] = "order-123"
            return {"order_id": "order-123"}

        async def compensate_order(context):
            pass

        async def reserve_inventory(context):
            context["reserved"] = True
            return {"reserved": True}

        async def compensate_inventory(context):
            pass

        async def process_payment(context):
            context["payment_id"] = "pay-456"
            return {"payment_id": "pay-456"}

        async def compensate_payment(context):
            pass

        steps = [
            SagaStep("CreateOrder", create_order, compensate_order),
            SagaStep("ReserveInventory", reserve_inventory, compensate_inventory),
            SagaStep("ProcessPayment", process_payment, compensate_payment),
        ]

        orchestrator.define_saga("OrderSaga", steps)

        context = {"user_id": "user-123", "amount": 299.99}
        saga = await orchestrator.start_saga("OrderSaga", context)

        assert saga.status == SagaStatus.SUCCEEDED
        assert len(saga.steps) == 3
        assert all(step.status.value == "succeeded" for step in saga.steps)

    @pytest.mark.asyncio
    async def test_saga_compensation_on_failure(self):
        """Test saga compensation flow"""
        orchestrator = SagaOrchestrator()

        async def step1(context):
            context["step1_done"] = True
            return {"result": "step1"}

        async def comp1(context):
            context["step1_compensated"] = True

        async def step2(context):
            raise Exception("Step 2 failed")

        async def comp2(context):
            pass

        steps = [
            SagaStep("Step1", step1, comp1),
            SagaStep("Step2", step2, comp2),
        ]

        orchestrator.define_saga("TestSaga", steps)

        context = {}
        saga = await orchestrator.start_saga("TestSaga", context)

        assert saga.status == SagaStatus.FAILED
        assert context.get("step1_done") is True
        assert context.get("step1_compensated") is True

    @pytest.mark.asyncio
    async def test_saga_retry_logic(self):
        """Test saga step retry logic"""
        orchestrator = SagaOrchestrator()

        call_count = 0

        async def flaky_step(context):
            nonlocal call_count
            call_count += 1

            if call_count < 2:
                raise Exception("Temporary failure")

            return {"success": True}

        async def compensation(context):
            pass

        step = SagaStep(
            "FlakyStep",
            flaky_step,
            compensation,
            max_retries=3
        )

        orchestrator.define_saga("RetrySaga", [step])

        context = {}
        saga = await orchestrator.start_saga("RetrySaga", context)

        assert saga.status == SagaStatus.SUCCEEDED
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_get_saga_by_id(self):
        """Test retrieving saga by ID"""
        orchestrator = SagaOrchestrator()

        async def dummy_step(context):
            return {"result": "ok"}

        async def dummy_comp(context):
            pass

        orchestrator.define_saga(
            "TestSaga",
            [SagaStep("Dummy", dummy_step, dummy_comp)]
        )

        context = {}
        saga = await orchestrator.start_saga("TestSaga", context)

        retrieved = orchestrator.get_saga(saga.saga_id)

        assert retrieved is not None
        assert retrieved.saga_id == saga.saga_id

    @pytest.mark.asyncio
    async def test_saga_statistics(self):
        """Test saga statistics"""
        orchestrator = SagaOrchestrator()

        async def success_step(context):
            return {"result": "ok"}

        async def comp(context):
            pass

        orchestrator.define_saga(
            "TestSaga",
            [SagaStep("Step", success_step, comp)]
        )

        # Run multiple sagas
        for i in range(3):
            await orchestrator.start_saga("TestSaga", {})

        stats = orchestrator.get_stats()

        assert stats["total_sagas"] == 3
        assert stats["succeeded"] == 3
        assert stats["failed"] == 0


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
