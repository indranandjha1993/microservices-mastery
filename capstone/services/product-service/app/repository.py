"""Repository pattern implementation for product data access."""

import uuid
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Product, Category, Inventory
from app.schemas import ProductCreate, ProductUpdate, CategoryCreate, InventoryUpdate
from app.cache import ProductCache


class CategoryRepository:
    """Repository for Category model database operations."""

    def __init__(self, session: AsyncSession, cache: ProductCache):
        """Initialize repository."""
        self.session = session
        self.cache = cache

    async def create(self, category_create: CategoryCreate) -> Category:
        """Create a new category."""
        category = Category(
            id=uuid.uuid4(),
            name=category_create.name,
            description=category_create.description,
        )
        self.session.add(category)
        await self.session.flush()
        await self.session.refresh(category)
        return category

    async def get_by_id(self, category_id: str) -> Optional[Category]:
        """Get category by ID."""
        result = await self.session.execute(
            select(Category).where(Category.id == uuid.UUID(category_id))
        )
        return result.scalars().first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Category]:
        """Get all categories."""
        result = await self.session.execute(
            select(Category).offset(skip).limit(limit)
        )
        return result.scalars().all()


class ProductRepository:
    """Repository for Product model database operations."""

    def __init__(self, session: AsyncSession, cache: ProductCache):
        """Initialize repository."""
        self.session = session
        self.cache = cache

    async def create(self, product_create: ProductCreate) -> Product:
        """Create a new product."""
        product = Product(
            id=uuid.uuid4(),
            category_id=uuid.UUID(product_create.category_id),
            name=product_create.name,
            description=product_create.description,
            sku=product_create.sku,
            price=product_create.price,
            cost=product_create.cost,
            weight=product_create.weight,
        )
        self.session.add(product)
        await self.session.flush()
        await self.session.refresh(product)
        return product

    async def get_by_id(self, product_id: str) -> Optional[Product]:
        """Get product by ID with caching."""
        # Try cache first
        cached = await self.cache.get_product(product_id)
        if cached:
            return cached

        result = await self.session.execute(
            select(Product).where(Product.id == uuid.UUID(product_id))
        )
        product = result.scalars().first()

        if product:
            await self.cache.set_product(product_id, product.__dict__)

        return product

    async def get_by_sku(self, sku: str) -> Optional[Product]:
        """Get product by SKU."""
        result = await self.session.execute(select(Product).where(Product.sku == sku))
        return result.scalars().first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Product]:
        """Get all products."""
        result = await self.session.execute(
            select(Product).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_by_category(
        self, category_id: str, skip: int = 0, limit: int = 100
    ) -> List[Product]:
        """Get all products in a category."""
        result = await self.session.execute(
            select(Product)
            .where(Product.category_id == uuid.UUID(category_id))
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def search(
        self,
        query: Optional[str] = None,
        category_id: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Product]:
        """Search products with filters."""
        stmt = select(Product)

        if query:
            stmt = stmt.where(
                (Product.name.ilike(f"%{query}%"))
                | (Product.description.ilike(f"%{query}%"))
            )

        if category_id:
            stmt = stmt.where(Product.category_id == uuid.UUID(category_id))

        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)

        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)

        stmt = stmt.offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update(self, product_id: str, product_update: ProductUpdate) -> Optional[Product]:
        """Update a product."""
        product = await self.get_by_id(product_id)
        if not product:
            return None

        update_data = product_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)

        await self.session.flush()
        await self.session.refresh(product)
        await self.cache.invalidate_product(product_id)
        return product


class InventoryRepository:
    """Repository for Inventory model database operations."""

    def __init__(self, session: AsyncSession, cache: ProductCache):
        """Initialize repository."""
        self.session = session
        self.cache = cache

    async def create(self, product_id: str, initial_quantity: int = 0) -> Inventory:
        """Create inventory record for a product."""
        inventory = Inventory(
            id=uuid.uuid4(),
            product_id=uuid.UUID(product_id),
            quantity_available=initial_quantity,
        )
        self.session.add(inventory)
        await self.session.flush()
        await self.session.refresh(inventory)
        return inventory

    async def get_by_product_id(self, product_id: str) -> Optional[Inventory]:
        """Get inventory by product ID."""
        # Try cache first
        cached = await self.cache.get_inventory(product_id)
        if cached:
            return cached

        result = await self.session.execute(
            select(Inventory).where(Inventory.product_id == uuid.UUID(product_id))
        )
        inventory = result.scalars().first()

        if inventory:
            await self.cache.set_inventory(product_id, inventory.__dict__)

        return inventory

    async def reserve_inventory(self, product_id: str, quantity: int) -> bool:
        """Reserve inventory for an order."""
        inventory = await self.get_by_product_id(product_id)
        if not inventory or inventory.quantity_available < quantity:
            return False

        inventory.quantity_available -= quantity
        inventory.quantity_reserved += quantity
        await self.session.flush()
        await self.cache.invalidate_inventory(product_id)
        return True

    async def release_inventory(self, product_id: str, quantity: int) -> bool:
        """Release reserved inventory (e.g., on order cancellation)."""
        inventory = await self.get_by_product_id(product_id)
        if not inventory or inventory.quantity_reserved < quantity:
            return False

        inventory.quantity_available += quantity
        inventory.quantity_reserved -= quantity
        await self.session.flush()
        await self.cache.invalidate_inventory(product_id)
        return True

    async def update(
        self, product_id: str, inventory_update: InventoryUpdate
    ) -> Optional[Inventory]:
        """Update inventory."""
        inventory = await self.get_by_product_id(product_id)
        if not inventory:
            return None

        update_data = inventory_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(inventory, field, value)

        await self.session.flush()
        await self.session.refresh(inventory)
        await self.cache.invalidate_inventory(product_id)
        return inventory
