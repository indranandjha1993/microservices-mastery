"""
User Bounded Context - Domain Models
Aggregates, entities, and value objects for user management.
"""

from datetime import datetime
from typing import Optional
from bounded_contexts.shared.value_objects import Email, Address, PhoneNumber, PersonName


class User:
    """
    User Aggregate Root
    Represents a customer in the system with all user-related state.
    """

    def __init__(
        self,
        user_id: str,
        email: Email,
        name: Optional[PersonName] = None,
        address: Optional[Address] = None,
        phone: Optional[PhoneNumber] = None,
    ):
        """Initialize a user aggregate."""
        self.user_id = user_id
        self.email = email
        self.name = name
        self.address = address
        self.phone = phone
        self.is_active = True
        self.created_at = datetime.now()
        self.updated_at = datetime.now()

    def update_email(self, new_email: Email) -> None:
        """Change user's email address."""
        if new_email == self.email:
            raise ValueError("New email is the same as current email")
        self.email = new_email
        self.updated_at = datetime.now()

    def update_address(self, new_address: Address) -> None:
        """Update user's address."""
        if new_address == self.address:
            raise ValueError("New address is the same as current address")
        self.address = new_address
        self.updated_at = datetime.now()

    def deactivate(self) -> None:
        """Deactivate user account."""
        if not self.is_active:
            raise ValueError("User is already inactive")
        self.is_active = False
        self.updated_at = datetime.now()

    def reactivate(self) -> None:
        """Reactivate user account."""
        if self.is_active:
            raise ValueError("User is already active")
        self.is_active = True
        self.updated_at = datetime.now()

    def __repr__(self) -> str:
        return f"<User(id={self.user_id}, email={self.email})>"


class UserProfile:
    """
    User Profile Entity
    Represents extended user information within the User aggregate.
    """

    def __init__(
        self,
        user_id: str,
        bio: Optional[str] = None,
        preferences: Optional[dict] = None,
    ):
        """Initialize user profile."""
        self.user_id = user_id
        self.bio = bio or ""
        self.preferences = preferences or {}
        self.updated_at = datetime.now()

    def update_bio(self, new_bio: str) -> None:
        """Update user bio."""
        if len(new_bio) > 500:
            raise ValueError("Bio cannot exceed 500 characters")
        self.bio = new_bio
        self.updated_at = datetime.now()

    def set_preference(self, key: str, value) -> None:
        """Set a user preference."""
        if not key or len(key) > 50:
            raise ValueError("Invalid preference key")
        self.preferences[key] = value
        self.updated_at = datetime.now()

    def __repr__(self) -> str:
        return f"<UserProfile(user_id={self.user_id})>"


class UserRole:
    """
    User Role Value Object
    Defines user roles and permissions.
    """

    ADMIN = "admin"
    CUSTOMER = "customer"
    GUEST = "guest"

    VALID_ROLES = {ADMIN, CUSTOMER, GUEST}

    def __init__(self, name: str):
        """Initialize user role."""
        if name not in self.VALID_ROLES:
            raise ValueError(f"Invalid role: {name}")
        self.name = name

    def is_admin(self) -> bool:
        """Check if role is admin."""
        return self.name == self.ADMIN

    def is_customer(self) -> bool:
        """Check if role is customer."""
        return self.name == self.CUSTOMER

    def has_permission(self, permission: str) -> bool:
        """Check if role has permission."""
        permissions = {
            self.ADMIN: {"read", "write", "delete", "admin"},
            self.CUSTOMER: {"read", "write"},
            self.GUEST: {"read"},
        }
        return permission in permissions.get(self.name, set())

    def __eq__(self, other) -> bool:
        if not isinstance(other, UserRole):
            return False
        return self.name == other.name

    def __repr__(self) -> str:
        return f"<UserRole({self.name})>"
