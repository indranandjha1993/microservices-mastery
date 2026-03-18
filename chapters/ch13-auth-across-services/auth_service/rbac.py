"""Role-Based Access Control (RBAC) implementation for microservices."""

from enum import Enum
from typing import Callable, Optional, Set

from .models import Permission, UserRole


class RBACException(Exception):
    """Base exception for RBAC violations."""

    pass


class InsufficientPermissionError(RBACException):
    """Raised when user lacks required permissions."""

    pass


class InsufficientRoleError(RBACException):
    """Raised when user lacks required role."""

    pass


class RoleHierarchy:
    """Manages role hierarchy and role-to-permission mappings."""

    # Define role hierarchy (roles inherit permissions from lower roles)
    ROLE_HIERARCHY = {
        UserRole.ADMIN: {UserRole.USER, UserRole.SERVICE, UserRole.VIEWER},
        UserRole.USER: {UserRole.VIEWER},
        UserRole.SERVICE: set(),
        UserRole.VIEWER: set(),
    }

    # Map roles to default permissions
    ROLE_PERMISSIONS = {
        UserRole.ADMIN: {
            Permission.READ_USERS,
            Permission.WRITE_USERS,
            Permission.DELETE_USERS,
            Permission.READ_DATA,
            Permission.WRITE_DATA,
            Permission.ADMIN_ACCESS,
        },
        UserRole.USER: {
            Permission.READ_DATA,
            Permission.WRITE_DATA,
        },
        UserRole.SERVICE: {
            Permission.READ_DATA,
        },
        UserRole.VIEWER: {
            Permission.READ_DATA,
        },
    }

    @classmethod
    def get_all_permissions(cls, roles: list[UserRole]) -> Set[Permission]:
        """
        Get all permissions for a set of roles, including inherited ones.

        Args:
            roles: List of user roles

        Returns:
            Set of all permissions from all roles and inherited roles
        """
        permissions = set()

        for role in roles:
            # Add direct permissions for this role
            permissions.update(cls.ROLE_PERMISSIONS.get(role, set()))

            # Add permissions from inherited roles
            inherited_roles = cls.ROLE_HIERARCHY.get(role, set())
            for inherited_role in inherited_roles:
                permissions.update(cls.ROLE_PERMISSIONS.get(inherited_role, set()))

        return permissions

    @classmethod
    def has_role(cls, user_roles: list[UserRole], required_role: UserRole) -> bool:
        """
        Check if user has a specific role or inherits it.

        Args:
            user_roles: List of user's roles
            required_role: Required role to check

        Returns:
            True if user has the role, False otherwise
        """
        return required_role in user_roles

    @classmethod
    def has_permission(
        cls, user_roles: list[UserRole], required_permission: Permission
    ) -> bool:
        """
        Check if user has a specific permission through their roles.

        Args:
            user_roles: List of user's roles
            required_permission: Required permission

        Returns:
            True if user has the permission, False otherwise
        """
        permissions = cls.get_all_permissions(user_roles)
        return required_permission in permissions

    @classmethod
    def has_any_role(
        cls, user_roles: list[UserRole], required_roles: Set[UserRole]
    ) -> bool:
        """
        Check if user has any of the specified roles.

        Args:
            user_roles: List of user's roles
            required_roles: Set of roles to check

        Returns:
            True if user has at least one of the roles
        """
        return any(role in user_roles for role in required_roles)

    @classmethod
    def has_all_roles(
        cls, user_roles: list[UserRole], required_roles: Set[UserRole]
    ) -> bool:
        """
        Check if user has all specified roles.

        Args:
            user_roles: List of user's roles
            required_roles: Set of roles to check

        Returns:
            True if user has all the roles
        """
        return all(role in user_roles for role in required_roles)

    @classmethod
    def has_any_permission(
        cls, user_roles: list[UserRole], required_permissions: Set[Permission]
    ) -> bool:
        """
        Check if user has any of the specified permissions.

        Args:
            user_roles: List of user's roles
            required_permissions: Set of permissions to check

        Returns:
            True if user has at least one permission
        """
        permissions = cls.get_all_permissions(user_roles)
        return any(perm in permissions for perm in required_permissions)

    @classmethod
    def has_all_permissions(
        cls, user_roles: list[UserRole], required_permissions: Set[Permission]
    ) -> bool:
        """
        Check if user has all specified permissions.

        Args:
            user_roles: List of user's roles
            required_permissions: Set of permissions to check

        Returns:
            True if user has all permissions
        """
        permissions = cls.get_all_permissions(user_roles)
        return all(perm in permissions for perm in required_permissions)


class PermissionChecker:
    """Utility for checking permissions in request handlers."""

    def __init__(self, user_roles: list[UserRole], user_permissions: Optional[list[str]] = None):
        """
        Initialize permission checker.

        Args:
            user_roles: List of user roles
            user_permissions: List of explicit user permissions (overrides role-based)
        """
        self.user_roles = user_roles
        self.user_permissions = set(user_permissions or [])
        self.role_hierarchy = RoleHierarchy()

    def require_role(self, required_role: UserRole) -> None:
        """
        Verify user has required role, raise exception if not.

        Args:
            required_role: Role to check

        Raises:
            InsufficientRoleError if user lacks the role
        """
        if not self.role_hierarchy.has_role(self.user_roles, required_role):
            raise InsufficientRoleError(
                f"User lacks required role: {required_role.value}"
            )

    def require_permission(self, required_permission: Permission) -> None:
        """
        Verify user has required permission, raise exception if not.

        Args:
            required_permission: Permission to check

        Raises:
            InsufficientPermissionError if user lacks the permission
        """
        # Check explicit permissions first
        if required_permission.value in self.user_permissions:
            return

        # Check role-based permissions
        if self.role_hierarchy.has_permission(self.user_roles, required_permission):
            return

        raise InsufficientPermissionError(
            f"User lacks required permission: {required_permission.value}"
        )

    def require_any_role(self, required_roles: Set[UserRole]) -> None:
        """
        Verify user has at least one of the required roles.

        Raises:
            InsufficientRoleError if user lacks all roles
        """
        if not self.role_hierarchy.has_any_role(self.user_roles, required_roles):
            raise InsufficientRoleError(
                f"User lacks any of the required roles: {[r.value for r in required_roles]}"
            )

    def require_all_roles(self, required_roles: Set[UserRole]) -> None:
        """
        Verify user has all required roles.

        Raises:
            InsufficientRoleError if user lacks any role
        """
        if not self.role_hierarchy.has_all_roles(self.user_roles, required_roles):
            raise InsufficientRoleError(
                f"User lacks all required roles: {[r.value for r in required_roles]}"
            )

    def require_any_permission(self, required_permissions: Set[Permission]) -> None:
        """
        Verify user has at least one of the required permissions.

        Raises:
            InsufficientPermissionError if user lacks all permissions
        """
        if not self.role_hierarchy.has_any_permission(
            self.user_roles, required_permissions
        ):
            raise InsufficientPermissionError(
                f"User lacks any of the required permissions: {[p.value for p in required_permissions]}"
            )

    def require_all_permissions(self, required_permissions: Set[Permission]) -> None:
        """
        Verify user has all required permissions.

        Raises:
            InsufficientPermissionError if user lacks any permission
        """
        if not self.role_hierarchy.has_all_permissions(
            self.user_roles, required_permissions
        ):
            raise InsufficientPermissionError(
                f"User lacks all required permissions: {[p.value for p in required_permissions]}"
            )

    def can_perform(self, required_permission: Permission) -> bool:
        """
        Check if user can perform an action (returns boolean instead of raising).

        Args:
            required_permission: Permission to check

        Returns:
            True if user has permission, False otherwise
        """
        if required_permission.value in self.user_permissions:
            return True
        return self.role_hierarchy.has_permission(
            self.user_roles, required_permission
        )


def require_permission(permission: Permission) -> Callable:
    """
    Decorator for FastAPI endpoints that require specific permission.

    Args:
        permission: Required permission

    Example:
        @require_permission(Permission.WRITE_DATA)
        async def update_data(request: Request):
            ...
    """

    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (set by auth middleware)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise InsufficientPermissionError("No user context")

            checker = PermissionChecker(
                current_user.get("roles", []),
                current_user.get("permissions", []),
            )
            checker.require_permission(permission)

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def require_role(role: UserRole) -> Callable:
    """
    Decorator for FastAPI endpoints that require specific role.

    Args:
        role: Required role

    Example:
        @require_role(UserRole.ADMIN)
        async def admin_endpoint(request: Request):
            ...
    """

    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (set by auth middleware)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise InsufficientRoleError("No user context")

            checker = PermissionChecker(current_user.get("roles", []))
            checker.require_role(role)

            return await func(*args, **kwargs)

        return wrapper

    return decorator
