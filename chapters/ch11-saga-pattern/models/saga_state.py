"""
Saga State Machine - State management for saga workflows

This module defines the state machine for saga execution,
including all valid states and transitions.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import uuid


class SagaState(str, Enum):
    """Valid states in the saga state machine"""
    PENDING = "pending"
    INVENTORY_RESERVED = "inventory_reserved"
    PAYMENT_PROCESSED = "payment_processed"
    COMPLETED = "completed"
    COMPENSATING = "compensating"
    FAILED = "failed"


class SagaTransition:
    """Manages state transitions and validation"""

    VALID_TRANSITIONS: Dict[SagaState, set] = {
        SagaState.PENDING: {
            SagaState.INVENTORY_RESERVED,
            SagaState.FAILED,
        },
        SagaState.INVENTORY_RESERVED: {
            SagaState.PAYMENT_PROCESSED,
            SagaState.COMPENSATING,
            SagaState.FAILED,
        },
        SagaState.PAYMENT_PROCESSED: {
            SagaState.COMPLETED,
            SagaState.COMPENSATING,
            SagaState.FAILED,
        },
        SagaState.COMPLETED: set(),
        SagaState.COMPENSATING: {
            SagaState.FAILED,
        },
        SagaState.FAILED: set(),
    }

    @staticmethod
    def is_valid_transition(current: SagaState, next_state: SagaState) -> bool:
        """Check if transition is valid"""
        return next_state in SagaTransition.VALID_TRANSITIONS.get(current, set())

    @staticmethod
    def can_compensate(state: SagaState) -> bool:
        """Check if state can be compensated"""
        return state in {
            SagaState.INVENTORY_RESERVED,
            SagaState.PAYMENT_PROCESSED,
        }


@dataclass
class SagaStateMachine:
    """State machine for saga execution"""

    saga_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    current_state: SagaState = SagaState.PENDING
    context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    error_message: Optional[str] = None

    def transition_to(self, next_state: SagaState) -> bool:
        """Transition to next state with validation"""
        if not SagaTransition.is_valid_transition(self.current_state, next_state):
            raise ValueError(
                f"Invalid transition from {self.current_state.value} to {next_state.value}"
            )

        self.current_state = next_state
        self.updated_at = datetime.now(timezone.utc)
        return True

    def set_error(self, message: str) -> None:
        """Set error message and transition to FAILED"""
        self.error_message = message
        if SagaTransition.is_valid_transition(self.current_state, SagaState.FAILED):
            self.current_state = SagaState.FAILED
            self.updated_at = datetime.now(timezone.utc)

    def is_completed(self) -> bool:
        """Check if saga is in completed state"""
        return self.current_state == SagaState.COMPLETED

    def is_failed(self) -> bool:
        """Check if saga is in failed state"""
        return self.current_state == SagaState.FAILED

    def is_compensating(self) -> bool:
        """Check if saga is in compensating state"""
        return self.current_state == SagaState.COMPENSATING

    def can_be_compensated(self) -> bool:
        """Check if saga can be compensated"""
        return SagaTransition.can_compensate(self.current_state)

    def get_state_info(self) -> Dict[str, Any]:
        """Get current state information"""
        return {
            "saga_id": self.saga_id,
            "state": self.current_state.value,
            "context": self.context,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "error": self.error_message,
        }
