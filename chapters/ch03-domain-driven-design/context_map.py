"""
Context Map Visualization
Shows the relationships between bounded contexts and their dependencies.
"""

from typing import List, Set, Dict, Tuple


class BoundedContext:
    """Represents a bounded context."""

    def __init__(self, name: str, description: str):
        """Initialize bounded context."""
        self.name = name
        self.description = description
        self.value_objects: List[str] = []
        self.aggregates: List[str] = []
        self.events: List[str] = []
        self.dependencies: Set[str] = set()

    def __repr__(self) -> str:
        return f"<BoundedContext({self.name})>"


# Define bounded contexts
contexts = {
    "User Context": BoundedContext(
        "User Context",
        "Manages user accounts, profiles, and authentication"
    ),
    "Order Context": BoundedContext(
        "Order Context",
        "Manages orders and fulfillment"
    ),
    "Product Context": BoundedContext(
        "Product Context",
        "Manages product catalog and inventory"
    ),
    "Payment Context": BoundedContext(
        "Payment Context",
        "Manages payment processing and billing"
    ),
}

# Configure User Context
contexts["User Context"].aggregates = ["User", "UserProfile"]
contexts["User Context"].value_objects = ["Email", "Address", "PhoneNumber", "PersonName"]
contexts["User Context"].events = ["UserCreated", "UserActivated", "UserDeactivated"]
contexts["User Context"].dependencies = set()

# Configure Order Context
contexts["Order Context"].aggregates = ["Order", "OrderItem"]
contexts["Order Context"].value_objects = ["Money", "Shipment"]
contexts["Order Context"].events = [
    "OrderCreated",
    "OrderConfirmed",
    "OrderShipped",
    "OrderDelivered",
    "OrderCancelled",
]
contexts["Order Context"].dependencies = {"User Context", "Product Context", "Payment Context"}

# Configure Product Context
contexts["Product Context"].aggregates = ["Product", "Inventory"]
contexts["Product Context"].value_objects = ["Money", "SKU"]
contexts["Product Context"].events = ["ProductCreated", "StockUpdated", "ProductDiscontinued"]
contexts["Product Context"].dependencies = set()

# Configure Payment Context
contexts["Payment Context"].aggregates = ["Payment", "Invoice"]
contexts["Payment Context"].value_objects = ["Money"]
contexts["Payment Context"].events = ["PaymentProcessed", "PaymentFailed", "RefundInitiated"]
contexts["Payment Context"].dependencies = {"Order Context"}


def print_context_map():
    """Print the context map in a human-readable format."""
    print("\n" + "=" * 80)
    print("BOUNDED CONTEXTS MAP")
    print("=" * 80 + "\n")

    for context_name, context in contexts.items():
        print(f"📦 {context_name}")
        print(f"   Description: {context.description}")

        if context.aggregates:
            print(f"   Aggregates: {', '.join(context.aggregates)}")

        if context.value_objects:
            print(f"   Value Objects: {', '.join(context.value_objects)}")

        if context.events:
            print(f"   Domain Events: {', '.join(context.events)}")

        if context.dependencies:
            print(f"   Dependencies: {', '.join(sorted(context.dependencies))}")

        print()


def print_context_relationships():
    """Print relationships between contexts."""
    print("\n" + "=" * 80)
    print("INTER-CONTEXT RELATIONSHIPS")
    print("=" * 80 + "\n")

    relationships = []
    for context_name, context in contexts.items():
        for dependency in context.dependencies:
            relationships.append((context_name, dependency))

    if not relationships:
        print("No explicit dependencies defined\n")
        return

    for source, target in sorted(relationships):
        print(f"  {source} → {target}")

    print()


def print_shared_value_objects():
    """Print value objects shared across contexts."""
    print("\n" + "=" * 80)
    print("SHARED VALUE OBJECTS (Shared Kernel)")
    print("=" * 80 + "\n")

    # Track value objects across contexts
    vo_usage: Dict[str, List[str]] = {}

    for context_name, context in contexts.items():
        for vo in context.value_objects:
            if vo not in vo_usage:
                vo_usage[vo] = []
            vo_usage[vo].append(context_name)

    # Print shared ones (used in multiple contexts)
    shared = {vo: contexts_list for vo, contexts_list in vo_usage.items() if len(contexts_list) > 1}

    if not shared:
        print("No explicitly shared value objects\n")
        return

    for vo in sorted(shared.keys()):
        contexts_using = shared[vo]
        print(f"  {vo}: used by {', '.join(contexts_using)}")

    print()


def print_event_subscriptions():
    """Print which contexts subscribe to which events."""
    print("\n" + "=" * 80)
    print("EVENT SUBSCRIPTIONS & ASYNC COMMUNICATION")
    print("=" * 80 + "\n")

    subscriptions = [
        ("Order Context", "OrderCreated", ["Inventory (reserve stock)", "Payment (process payment)"]),
        ("Order Context", "OrderConfirmed", ["Shipping (prepare shipment)"]),
        ("Order Context", "OrderShipped", ["User (send notification)", "Analytics (track shipment)"]),
        ("Order Context", "OrderDelivered", ["User (send confirmation)", "Analytics (record delivery)"]),
        ("Payment Context", "PaymentProcessed", ["Order (confirm order)"]),
        ("Product Context", "StockUpdated", ["Analytics (monitor inventory)"]),
    ]

    for source_context, event, handlers in subscriptions:
        print(f"  Event: {event} (from {source_context})")
        for handler in handlers:
            print(f"    └─ Handled by: {handler}")

    print()


def print_architecture_patterns():
    """Print architecture patterns used."""
    print("\n" + "=" * 80)
    print("ARCHITECTURE PATTERNS")
    print("=" * 80 + "\n")

    patterns = {
        "Aggregate Pattern": "Order, Product, Payment are treated as atomic units",
        "Repository Pattern": "Data access abstraction for each aggregate",
        "Value Objects": "Money, Email, Address encapsulate validation rules",
        "Domain Events": "Async communication between contexts via events",
        "Domain Services": "Business logic coordination across aggregates",
        "Anti-Corruption Layer": "Translation layer when integrating legacy systems",
    }

    for pattern, description in patterns.items():
        print(f"  {pattern}")
        print(f"    {description}")

    print()


def print_deployment_recommendations():
    """Print microservice extraction recommendations."""
    print("\n" + "=" * 80)
    print("MICROSERVICE EXTRACTION RECOMMENDATIONS")
    print("=" * 80 + "\n")

    print("Based on the bounded contexts, these services could be extracted:\n")

    recommendations = [
        ("User Service", ["User Context"], "Handle user accounts, profiles, authentication"),
        ("Product Service", ["Product Context"], "Manage catalog, inventory, pricing"),
        ("Order Service", ["Order Context"], "Process orders, manage fulfillment"),
        ("Payment Service", ["Payment Context"], "Process payments, manage invoices"),
    ]

    for service_name, contexts_included, responsibility in recommendations:
        print(f"  {service_name}")
        print(f"    Contexts: {', '.join(contexts_included)}")
        print(f"    Responsibility: {responsibility}")
        print()


def print_cross_cutting_concerns():
    """Print cross-cutting concerns that should be shared."""
    print("\n" + "=" * 80)
    print("CROSS-CUTTING CONCERNS (Shared Infrastructure)")
    print("=" * 80 + "\n")

    concerns = [
        "Logging & Observability",
        "Authentication & Authorization",
        "Request/Response validation",
        "Error handling & exceptions",
        "Configuration management",
        "Database connection pooling",
        "Caching strategy",
        "Event bus / Message broker",
    ]

    for concern in concerns:
        print(f"  • {concern}")

    print()


def main():
    """Print complete context map."""
    print_context_map()
    print_context_relationships()
    print_shared_value_objects()
    print_event_subscriptions()
    print_architecture_patterns()
    print_deployment_recommendations()
    print_cross_cutting_concerns()

    print("=" * 80)
    print("Context Map Summary")
    print("=" * 80)
    print(f"Total Bounded Contexts: {len(contexts)}")
    total_aggregates = sum(len(c.aggregates) for c in contexts.values())
    total_vos = sum(len(c.value_objects) for c in contexts.values())
    total_events = sum(len(c.events) for c in contexts.values())
    print(f"Total Aggregates: {total_aggregates}")
    print(f"Total Value Objects: {total_vos}")
    print(f"Total Domain Events: {total_events}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
