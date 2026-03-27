"""API routes for the product service."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    CategoryCreate,
    CategoryResponse,
    InventoryResponse,
    InventoryUpdate,
    ProductWithInventoryResponse,
    SearchProductsRequest,
)
from app.repository import ProductRepository, CategoryRepository, InventoryRepository
from app.dependencies import get_session, get_cache
from app.cache import ProductCache

router = APIRouter(prefix="/api/v1", tags=["products"])
logger = logging.getLogger(__name__)


# Category endpoints
@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_create: CategoryCreate,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> CategoryResponse:
    """Create a new product category."""
    repo = CategoryRepository(session, cache)
    category = await repo.create(category_create)
    await session.commit()
    return CategoryResponse.from_orm(category)


@router.get("/categories/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: str,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> CategoryResponse:
    """Get category by ID."""
    repo = CategoryRepository(session, cache)
    category = await repo.get_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return CategoryResponse.from_orm(category)


@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> list[CategoryResponse]:
    """List all categories."""
    repo = CategoryRepository(session, cache)
    categories = await repo.get_all(skip, limit)
    return [CategoryResponse.from_orm(cat) for cat in categories]


# Product endpoints
@router.post("/products", response_model=ProductWithInventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_create: ProductCreate,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> ProductWithInventoryResponse:
    """Create a new product."""
    prod_repo = ProductRepository(session, cache)
    inv_repo = InventoryRepository(session, cache)

    product = await prod_repo.create(product_create)
    inventory = await inv_repo.create(str(product.id))
    await session.commit()

    return ProductWithInventoryResponse(
        product=ProductResponse.from_orm(product),
        inventory=InventoryResponse.from_orm(inventory),
    )


@router.get("/products/{product_id}", response_model=ProductWithInventoryResponse)
async def get_product(
    product_id: str,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> ProductWithInventoryResponse:
    """Get product by ID with inventory."""
    prod_repo = ProductRepository(session, cache)
    inv_repo = InventoryRepository(session, cache)

    product = await prod_repo.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    inventory = await inv_repo.get_by_product_id(product_id)
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")

    return ProductWithInventoryResponse(
        product=ProductResponse.from_orm(product),
        inventory=InventoryResponse.from_orm(inventory),
    )


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    product_update: ProductUpdate,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> ProductResponse:
    """Update a product."""
    repo = ProductRepository(session, cache)
    product = await repo.update(product_id, product_update)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    await session.commit()
    return ProductResponse.from_orm(product)


@router.get("/products", response_model=list[ProductResponse])
async def list_products(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> list[ProductResponse]:
    """List all products."""
    repo = ProductRepository(session, cache)
    products = await repo.get_all(skip, limit)
    return [ProductResponse.from_orm(prod) for prod in products]


@router.post("/products/search", response_model=list[ProductResponse])
async def search_products(
    search: SearchProductsRequest,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> list[ProductResponse]:
    """Search products with filters."""
    repo = ProductRepository(session, cache)
    products = await repo.search(
        query=search.query,
        category_id=search.category_id,
        min_price=search.min_price,
        max_price=search.max_price,
        skip=search.skip,
        limit=search.limit,
    )
    return [ProductResponse.from_orm(prod) for prod in products]


# Inventory endpoints
@router.get("/inventory/{product_id}", response_model=InventoryResponse)
async def get_inventory(
    product_id: str,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> InventoryResponse:
    """Get inventory for a product."""
    repo = InventoryRepository(session, cache)
    inventory = await repo.get_by_product_id(product_id)
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")
    return InventoryResponse.from_orm(inventory)


@router.post("/inventory/{product_id}/reserve", status_code=status.HTTP_200_OK)
async def reserve_inventory(
    product_id: str,
    quantity: int = Query(..., gt=0),
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> dict:
    """Reserve inventory for an order."""
    repo = InventoryRepository(session, cache)
    reserved = await repo.reserve_inventory(product_id, quantity)
    if not reserved:
        raise HTTPException(status_code=400, detail="Insufficient inventory")
    await session.commit()
    return {"success": True, "product_id": product_id, "quantity_reserved": quantity}


@router.post("/inventory/{product_id}/release", status_code=status.HTTP_200_OK)
async def release_inventory(
    product_id: str,
    quantity: int = Query(..., gt=0),
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> dict:
    """Release reserved inventory."""
    repo = InventoryRepository(session, cache)
    released = await repo.release_inventory(product_id, quantity)
    if not released:
        raise HTTPException(status_code=400, detail="Cannot release inventory")
    await session.commit()
    return {"success": True, "product_id": product_id, "quantity_released": quantity}


@router.put("/inventory/{product_id}", response_model=InventoryResponse)
async def update_inventory(
    product_id: str,
    inventory_update: InventoryUpdate,
    session: AsyncSession = Depends(get_session),
    cache: ProductCache = Depends(get_cache),
) -> InventoryResponse:
    """Update inventory."""
    repo = InventoryRepository(session, cache)
    inventory = await repo.update(product_id, inventory_update)
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")
    await session.commit()
    return InventoryResponse.from_orm(inventory)
