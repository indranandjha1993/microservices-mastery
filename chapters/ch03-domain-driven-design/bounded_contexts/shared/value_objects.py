"""
Shared Value Objects
Value objects are immutable objects defined by their values, not identity.
These are used across multiple bounded contexts.
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Money:
    """
    Value object representing a monetary amount.
    Encapsulates currency and amount validation.
    """
    amount: float
    currency: str = "USD"

    def __post_init__(self):
        """Validate money values."""
        if self.amount < 0:
            raise ValueError("Money amount cannot be negative")
        if not self.currency or len(self.currency) != 3:
            raise ValueError("Currency must be a 3-letter code")

    def __add__(self, other: 'Money') -> 'Money':
        """Add two money objects."""
        if self.currency != other.currency:
            raise ValueError("Cannot add money in different currencies")
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: 'Money') -> 'Money':
        """Subtract two money objects."""
        if self.currency != other.currency:
            raise ValueError("Cannot subtract money in different currencies")
        result = self.amount - other.amount
        if result < 0:
            raise ValueError("Result cannot be negative")
        return Money(result, self.currency)

    def __mul__(self, multiplier: float) -> 'Money':
        """Multiply money by a scalar."""
        if not isinstance(multiplier, (int, float)):
            raise TypeError("Multiplier must be a number")
        return Money(self.amount * multiplier, self.currency)

    def __truediv__(self, divisor: float) -> 'Money':
        """Divide money by a scalar."""
        if divisor == 0:
            raise ValueError("Cannot divide by zero")
        return Money(self.amount / divisor, self.currency)

    def __repr__(self) -> str:
        return f"Money({self.amount} {self.currency})"

    def is_zero(self) -> bool:
        """Check if amount is zero."""
        return self.amount == 0


@dataclass(frozen=True)
class Email:
    """
    Value object representing an email address.
    Encapsulates email validation rules.
    """
    value: str

    # Email validation regex
    EMAIL_PATTERN = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )

    def __post_init__(self):
        """Validate email format."""
        if not self.value or not self.EMAIL_PATTERN.match(self.value):
            raise ValueError(f"Invalid email format: {self.value}")

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Email({self.value})"

    def domain(self) -> str:
        """Extract domain from email."""
        return self.value.split('@')[1]

    def local_part(self) -> str:
        """Extract local part (before @) from email."""
        return self.value.split('@')[0]


@dataclass(frozen=True)
class Address:
    """
    Value object representing a physical address.
    Encapsulates address validation and formatting.
    """
    street: str
    city: str
    state: str
    zip_code: str
    country: str = "USA"
    apartment: Optional[str] = None

    def __post_init__(self):
        """Validate address components."""
        if not all([self.street, self.city, self.state, self.zip_code]):
            raise ValueError("All address fields except apartment are required")
        if len(self.zip_code) < 5:
            raise ValueError("ZIP code must be at least 5 characters")

    def __str__(self) -> str:
        """Format address as string."""
        lines = [self.street]
        if self.apartment:
            lines[-1] += f" Apt {self.apartment}"
        lines.append(f"{self.city}, {self.state} {self.zip_code}")
        lines.append(self.country)
        return "\n".join(lines)

    def __repr__(self) -> str:
        apt = f" Apt {self.apartment}" if self.apartment else ""
        return f"Address({self.street}{apt}, {self.city}, {self.state} {self.zip_code})"

    def single_line(self) -> str:
        """Format address as single line."""
        apt = f" Apt {self.apartment}" if self.apartment else ""
        return f"{self.street}{apt}, {self.city}, {self.state} {self.zip_code}, {self.country}"


@dataclass(frozen=True)
class PhoneNumber:
    """
    Value object representing a phone number.
    Encapsulates phone number validation.
    """
    value: str
    country_code: str = "US"

    def __post_init__(self):
        """Validate phone number."""
        # Simple validation - in production, use libphonenumber
        clean_number = self.value.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
        if not clean_number.isdigit() or len(clean_number) < 10:
            raise ValueError(f"Invalid phone number: {self.value}")

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"PhoneNumber({self.value})"

    def normalized(self) -> str:
        """Return normalized phone number (digits only)."""
        return self.value.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")


@dataclass(frozen=True)
class PersonName:
    """
    Value object representing a person's name.
    Separates first and last names for proper handling.
    """
    first_name: str
    last_name: str

    def __post_init__(self):
        """Validate name components."""
        if not self.first_name or not self.last_name:
            raise ValueError("First name and last name are required")
        if len(self.first_name) > 50 or len(self.last_name) > 50:
            raise ValueError("Names must be less than 50 characters")

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"PersonName('{self.first_name} {self.last_name}')"

    def full_name(self) -> str:
        """Get full name."""
        return str(self)

    def initials(self) -> str:
        """Get name initials."""
        return f"{self.first_name[0]}{self.last_name[0]}".upper()
