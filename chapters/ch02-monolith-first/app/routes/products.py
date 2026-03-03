"""
Product management routes.
Handles CRUD operations for the product catalog.
"""

from typing import Annotated
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, Query
from app.database import get_session
from app.models import Product
from app.schemas import ProductCreate, ProductUpdate, ProductResponse, ProductListResponse

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/", response_model=ProductListResponse)
async def list_products(
    session: Annotated[AsyncSession, Depends(get_session)],
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    in_stock: bool = Query(False),
) -> ProductListResponse:
    """
    List all products with pagination and optional filtering.

    - **skip**: Number of products to skip (default: 0)
    - **limit**: Maximum number of products to return (default: 10, max: 100)
    - **in_stock**: Filter to only show products with stock available
    """
    # Build base query
    query = select(Product)

    # Filter by availability if requested
    if in_stock:
        query = query.where(Product.stock > 0)

    # Get total count
    count_query = select(func.count(Product.id))
    if in_stock:
        count_query = count_query.where(Product.stock > 0)
    count_result = await session.execute(count_query)
    total = count_result.scalar()

    # Get paginated results
    query = query.offset(skip).limit(limit)
    result = await session.execute(query)
    products = result.scalars().all()

    return ProductListResponse(
        total=total,
        skip=skip,
        limit=limit,
        items=[ProductResponse.model_validate(p) for p in products]
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProductResponse:
    """
    Get a specific product by ID.

    - **product_id**: The product's unique identifier
    """
    query = select(Product).where(Product.id == product_id)
    result = await session.execute(query)
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return ProductResponse.model_validate(product)


@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    product_data: ProductCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProductResponse:
    """
    Create a new product.

    - **name**: Product name (required)
    - **description**: Product description (optional)
    - **price**: Price in USD (required, must be > 0)
    - **stock**: Initial stock quantity (default: 0)
    """
    # Create new product
    product = Product(
        name=product_data.name,
        description=product_data.description,
        price=product_data.price,
        stock=product_data.stock,
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)

    return ProductResponse.model_validate(product)


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProductResponse:
    """
    Update a product's information.

    - **product_id**: The product's unique identifier
    - **name**: New product name (optional)
    - **description**: New description (optional)
    - **price**: New price (optional)
    - **stock**: New stock quantity (optional)
    - **is_available**: Availability status (optional)
    """
    query = select(Product).where(Product.id == product_id)
    result = await session.execute(query)
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Update fields if provided
    if product_data.name is not None:
        product.name = product_data.name

    if product_data.description is not None:
        product.description = product_data.description

    if product_data.price is not None:
        product.price = product_data.price

    if product_data.stock is not None:
        product.stock = product_data.stock

    if product_data.is_available is not None:
        product.is_available = product_data.is_available

    session.add(product)
    await session.commit()
    await session.refresh(product)

    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """
    Delete a product from the catalog.

    - **product_id**: The product's unique identifier
    """
    query = select(Product).where(Product.id == product_id)
    result = await session.execute(query)
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    await session.delete(product)
    await session.commit()


@router.post("/{product_id}/restock")
async def restock_product(
    product_id: int,
    quantity: int = Query(..., gt=0),
    session: Annotated[AsyncSession, Depends(get_session)] = Depends(get_session),
) -> ProductResponse:
    """
    Add stock to a product.

    - **product_id**: The product's unique identifier
    - **quantity**: Quantity to add (must be > 0)
    """
    query = select(Product).where(Product.id == product_id)
    result = await session.execute(query)
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.stock += quantity
    session.add(product)
    await session.commit()
    await session.refresh(product)

    return ProductResponse.model_validate(product)
