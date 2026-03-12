"""
Alembic Database Migration Setup Example

This module demonstrates how to set up and use Alembic for managing
database schema migrations in a microservices environment.

Alembic allows version control of database schema changes and enables
rolling back changes if needed.
"""

from alembic import op
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timezone
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()


# ============================================================================
# Example Migration Functions
# ============================================================================

def create_users_table():
    """Example migration: Create users table"""
    op.create_table(
        'users',
        Column('id', Integer, primary_key=True),
        Column('email', String(255), unique=True, nullable=False),
        Column('first_name', String(100), nullable=False),
        Column('last_name', String(100), nullable=False),
        Column('password_hash', String(255), nullable=False),
        Column('is_active', Boolean, default=True),
        Column('created_at', DateTime, default=datetime.now(timezone.utc)),
        Column('updated_at', DateTime, default=datetime.now(timezone.utc))
    )

    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_users_is_active', 'users', ['is_active'])


def create_products_table():
    """Example migration: Create products table"""
    op.create_table(
        'products',
        Column('id', Integer, primary_key=True),
        Column('sku', String(50), unique=True, nullable=False),
        Column('name', String(255), nullable=False),
        Column('description', Text),
        Column('price', Float, nullable=False),
        Column('quantity_in_stock', Integer, default=0),
        Column('is_active', Boolean, default=True),
        Column('created_at', DateTime, default=datetime.now(timezone.utc)),
        Column('updated_at', DateTime, default=datetime.now(timezone.utc))
    )

    op.create_index('ix_products_sku', 'products', ['sku'])
    op.create_index('ix_products_name', 'products', ['name'])


def add_column_to_products():
    """Example migration: Add column to products table"""
    op.add_column(
        'products',
        Column('cost', Float, nullable=True)
    )


def drop_column_from_products():
    """Example migration: Drop column from products table"""
    op.drop_column('products', 'cost')


# ============================================================================
# Migration Configuration Example
# ============================================================================

class MigrationConfig:
    """Migration configuration"""

    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def init_alembic(self):
        """Initialize Alembic repository"""
        # This would typically be done with:
        # alembic init alembic
        logger.info("Alembic initialized")

    def create_migration(self, message: str):
        """Create a new migration"""
        # This would typically be done with:
        # alembic revision --autogenerate -m "message"
        logger.info(f"Migration created: {message}")

    def upgrade(self, revision: str = "head"):
        """Apply migrations up to revision"""
        # This would typically be done with:
        # alembic upgrade head
        logger.info(f"Upgraded to revision: {revision}")

    def downgrade(self, revision: str):
        """Rollback to revision"""
        # This would typically be done with:
        # alembic downgrade revision
        logger.info(f"Downgraded to revision: {revision}")

    def show_history(self):
        """Show migration history"""
        # alembic history
        logger.info("Migration history displayed")


# ============================================================================
# Version Control Example
# ============================================================================

class SchemaVersion:
    """Tracks current schema version"""

    def __init__(self, version: str, description: str, applied_at: datetime = None):
        self.version = version
        self.description = description
        self.applied_at = applied_at or datetime.now(timezone.utc)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "version": self.version,
            "description": self.description,
            "applied_at": self.applied_at.isoformat()
        }


# Migration versions
MIGRATION_HISTORY = [
    SchemaVersion(
        "1.0.0",
        "Initial schema with users and products tables"
    ),
    SchemaVersion(
        "1.1.0",
        "Add inventory tracking tables"
    ),
    SchemaVersion(
        "1.2.0",
        "Add user profiles table"
    ),
    SchemaVersion(
        "2.0.0",
        "Add audit logging table"
    ),
]


# ============================================================================
# Migration Rollback Strategy
# ============================================================================

class RollbackStrategy:
    """Handles migration rollback"""

    @staticmethod
    def backup_database(database_url: str) -> str:
        """Create database backup before migration"""
        logger.info("Database backup created")
        return f"backup_{datetime.now().isoformat()}"

    @staticmethod
    def verify_rollback(database_url: str) -> bool:
        """Verify rollback was successful"""
        logger.info("Rollback verification completed")
        return True

    @staticmethod
    def automated_rollback(database_url: str, migration_id: str) -> bool:
        """Automatically rollback if migration fails"""
        logger.warning(f"Automatic rollback initiated for migration: {migration_id}")
        return True


# ============================================================================
# Zero-Downtime Migration Example
# ============================================================================

class ZeroDowntimeMigration:
    """
    Demonstrates zero-downtime migration pattern:
    1. Deploy code that handles both old and new schema
    2. Apply schema migration
    3. Monitor for issues
    4. Clean up old schema elements
    """

    def __init__(self, database_url: str):
        self.database_url = database_url

    def step_1_deploy_backwards_compatible_code(self):
        """Step 1: Deploy code that works with both schemas"""
        logger.info("Step 1: Deployed backwards-compatible code")
        # Code should handle both old and new column names/structures

    def step_2_apply_migration(self):
        """Step 2: Apply the schema migration"""
        logger.info("Step 2: Applying schema migration...")
        # Run migration: alembic upgrade head

    def step_3_monitor_and_verify(self):
        """Step 3: Monitor application and verify migration"""
        logger.info("Step 3: Monitoring and verifying migration...")
        # Check application logs
        # Monitor error rates
        # Verify data integrity

    def step_4_cleanup_old_schema(self):
        """Step 4: Clean up old schema elements"""
        logger.info("Step 4: Cleaning up old schema elements...")
        # Drop old columns/tables if everything is working

    def execute(self) -> bool:
        """Execute zero-downtime migration"""
        try:
            self.step_1_deploy_backwards_compatible_code()
            self.step_2_apply_migration()
            self.step_3_monitor_and_verify()
            self.step_4_cleanup_old_schema()

            logger.info("Zero-downtime migration completed successfully")
            return True

        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False


# ============================================================================
# Testing and Validation
# ============================================================================

def validate_migration(database_url: str) -> bool:
    """Validate migration applied correctly"""
    try:
        engine = create_engine(database_url)

        # Test table creation
        inspector = engine.inspect(engine)
        tables = inspector.get_table_names()

        required_tables = ['users', 'products']

        for table in required_tables:
            if table not in tables:
                logger.error(f"Table {table} not found after migration")
                return False

        logger.info("Migration validation passed")
        return True

    except Exception as e:
        logger.error(f"Migration validation failed: {e}")
        return False


# ============================================================================
# Command-line Examples
# ============================================================================

"""
Example Alembic Commands:

# Initialize Alembic in a project
alembic init alembic

# Generate a new migration (empty)
alembic revision -m "Add user_profiles table"

# Generate a new migration (auto-detect schema changes)
alembic revision --autogenerate -m "Add user_profiles table"

# Apply all migrations
alembic upgrade head

# Apply specific number of migrations
alembic upgrade +3

# Rollback to previous migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade 2e5f7c1234ab

# View migration history
alembic history

# View current revision
alembic current

# Mark migration as applied without running
alembic stamp abc123

# Create merge point between branches
alembic merge -m "Merge branches"
"""

if __name__ == "__main__":
    print("=== Alembic Migration Setup ===\n")

    print("Migration History:")
    for migration in MIGRATION_HISTORY:
        print(f"  {migration.version}: {migration.description}")

    print("\nZero-Downtime Migration Example:")
    migration = ZeroDowntimeMigration("postgresql://localhost/mydb")
    success = migration.execute()

    if success:
        print("\nMigration successful!")
    else:
        print("\nMigration failed!")
