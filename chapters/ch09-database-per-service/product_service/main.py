"""
Product Service - Microservice with Database per Service Pattern

This service manages product inventory independently with its own
PostgreSQL database instance, separate from other services.
"""

import logging
from typing import List, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Query, Header
from sqlalchemy.orm import Session

from product_service.models import (
    ProductDB, InventoryDB, PriceHistoryDB,
    Product, ProductCreate, ProductUpdate,
    Inventory, InventoryCreate, InventoryUpdate,
    PriceHistory, ProductWithInventory
)
from product_service.database import (
    init_database, get_db_session, Database
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Product Service",
    description="Microservice for managing products (Database per Service Pattern)",
    version="1.0.0"
)

# Database initialization
db: Optional[Database] = None


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    global db
    db = init_database("postgresql://postgres:postgres@localhost:5432/product_service")
    logger.info("Product Service started")


@app.on_event("shutdown")
async def shutdown_event():
    """Close database on shutdown"""
    if db:
        db.close()
    logger.info("Product Service stopped")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_healthy = db.health_check() if db else False

    return {
        "status": "healthy",
        "service": "product-service",
        "database": "healthy" if db_healthy else "unhealthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# Product endpoints

@app.get("/products", response_model=List[Product])
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    is_active: Optional[bool] = None,
    is_available: Optional[bool] = None,
    category_id: Optional[int] = None,
    session: Session = Depends(get_db_session)
):
    """List all products"""
    query = session.query(ProductDB)

    if is_active is not None:
        query = query.filter(ProductDB.is_active == is_active)

    if is_available is not None:
        query = query.filter(ProductDB.is_available == is_available)

    if category_id is not None:
        query = query.filter(ProductDB.category_id == category_id)

    products = query.offset(skip).limit(limit).all()
    return products


@app.get("/products/{product_id}", response_model=ProductWithInventory)
async def get_product(
    product_id: int,
    session: Session = Depends(get_db_session)
):
    """Get product by ID"""
    product = session.query(ProductDB).filter(ProductDB.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Get inventory
    inventory = session.query(InventoryDB).filter(
        InventoryDB.product_id == product_id
    ).first()

    return {
        **product.to_dict(),
        "inventory": inventory.to_dict() if inventory else None
    }


@app.post("/products", response_model=Product, status_code=201)
async def create_product(
    product: ProductCreate,
    session: Session = Depends(get_db_session)
):
    """Create a new product"""

    # Check if SKU already exists
    existing = session.query(ProductDB).filter(ProductDB.sku == product.sku).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Product with this SKU already exists"
        )

    # Create product
    db_product = ProductDB(**product.dict())
    session.add(db_product)
    session.commit()
    session.refresh(db_product)

    # Create inventory record
    inventory = InventoryDB(
        product_id=db_product.id,
        total_units=product.quantity_in_stock
    )
    session.add(inventory)
    session.commit()

    logger.info(f"Created product: {db_product.name} (SKU: {db_product.sku})")

    return db_product


@app.put("/products/{product_id}", response_model=Product)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    session: Session = Depends(get_db_session)
):
    """Update a product"""

    db_product = session.query(ProductDB).filter(ProductDB.id == product_id).first()

    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Track price change
    if product_update.price and product_update.price != db_product.price:
        old_price = db_product.price

        price_history = PriceHistoryDB(
            product_id=product_id,
            old_price=old_price,
            new_price=product_update.price,
            change_reason="Manual update"
        )
        session.add(price_history)

    # Update fields
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)

    session.commit()
    session.refresh(db_product)

    logger.info(f"Updated product: {db_product.name}")

    return db_product


@app.delete("/products/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    session: Session = Depends(get_db_session)
):
    """Delete a product (soft delete)"""

    db_product = session.query(ProductDB).filter(ProductDB.id == product_id).first()

    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")

    db_product.is_active = False
    db_product.deleted_at = datetime.now(timezone.utc)
    session.commit()

    logger.info(f"Deleted product: {db_product.name}")


# Inventory endpoints

@app.get("/products/{product_id}/inventory", response_model=Inventory)
async def get_inventory(
    product_id: int,
    session: Session = Depends(get_db_session)
):
    """Get inventory for a product"""

    inventory = session.query(InventoryDB).filter(
        InventoryDB.product_id == product_id
    ).first()

    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")

    return inventory


@app.put("/products/{product_id}/inventory", response_model=Inventory)
async def update_inventory(
    product_id: int,
    inventory_update: InventoryUpdate,
    session: Session = Depends(get_db_session)
):
    """Update inventory for a product"""

    inventory = session.query(InventoryDB).filter(
        InventoryDB.product_id == product_id
    ).first()

    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")

    # Update fields
    update_data = inventory_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(inventory, field, value)

    inventory.last_counted_at = datetime.now(timezone.utc)
    session.commit()
    session.refresh(inventory)

    logger.info(f"Updated inventory for product: {product_id}")

    return inventory


@app.post("/products/{product_id}/inventory/reserve", response_model=Inventory)
async def reserve_inventory(
    product_id: int,
    units: int = Query(..., gt=0),
    session: Session = Depends(get_db_session)
):
    """Reserve inventory units"""

    inventory = session.query(InventoryDB).filter(
        InventoryDB.product_id == product_id
    ).first()

    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")

    available = inventory.total_units - inventory.reserved_units - inventory.damaged_units

    if units > available:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough inventory. Available: {available}"
        )

    inventory.reserved_units += units
    session.commit()
    session.refresh(inventory)

    logger.info(f"Reserved {units} units for product: {product_id}")

    return inventory


# Price history endpoints

@app.get("/products/{product_id}/price-history", response_model=List[PriceHistory])
async def get_price_history(
    product_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    session: Session = Depends(get_db_session)
):
    """Get price history for a product"""

    history = session.query(PriceHistoryDB).filter(
        PriceHistoryDB.product_id == product_id
    ).order_by(PriceHistoryDB.changed_at.desc()).offset(skip).limit(limit).all()

    return history


# Statistics endpoint

@app.get("/stats")
async def get_stats(session: Session = Depends(get_db_session)):
    """Get service statistics"""

    total_products = session.query(ProductDB).count()
    active_products = session.query(ProductDB).filter(ProductDB.is_active == True).count()
    available_products = session.query(ProductDB).filter(ProductDB.is_available == True).count()

    # Total inventory value
    result = session.query(ProductDB, InventoryDB).join(
        InventoryDB, ProductDB.id == InventoryDB.product_id
    ).all()

    total_value = sum(
        p.price * inv.total_units for p, inv in result
    ) if result else 0

    return {
        "service": "product-service",
        "total_products": total_products,
        "active_products": active_products,
        "available_products": available_products,
        "total_inventory_value": f"${total_value:.2f}"
    }


if __name__ == "__main__":
    import uvicorn

    print("Starting Product Service")
    print("=" * 50)
    print("Service: Product Management")
    print("Database: PostgreSQL (product_service)")
    print("API Docs: http://localhost:8002/docs")
    print("=" * 50)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level="info"
    )
