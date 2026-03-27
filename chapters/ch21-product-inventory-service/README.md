# Chapter 21: Product & Inventory Service

## Implementation Details

The Product Service manages product catalogs, categories, and real-time inventory tracking with Redis caching.

**See capstone implementation**: [services/product-service](/../../capstone/services/product-service/)

### Key Features

- **Product Management**: CRUD operations for products
- **Category Management**: Organize products by category
- **Inventory Tracking**: Real-time stock management
- **Redis Caching**: Cache products and inventory for performance
- **Search & Filter**: Full-text search with price range filtering
- **Inventory Reserve/Release**: Support for order workflows

### Files

- `app/main.py`: FastAPI application
- `app/models.py`: Product, Category, and Inventory SQLAlchemy models
- `app/schemas.py`: Pydantic validation schemas
- `app/cache.py`: Redis caching layer with TTL support
- `app/repository.py`: Data access for products, categories, inventory
- `app/routes.py`: REST API endpoints
- `tests/test_api.py`: Test suite

### API Endpoints

- `POST /api/v1/categories`: Create category
- `GET /api/v1/categories/{id}`: Get category
- `GET /api/v1/categories`: List categories
- `POST /api/v1/products`: Create product
- `GET /api/v1/products/{id}`: Get product with inventory
- `PUT /api/v1/products/{id}`: Update product
- `GET /api/v1/products`: List products
- `POST /api/v1/products/search`: Search products with filters
- `GET /api/v1/inventory/{product_id}`: Get inventory
- `POST /api/v1/inventory/{product_id}/reserve`: Reserve inventory
- `POST /api/v1/inventory/{product_id}/release`: Release inventory

### Caching Strategy

- Products cached for 1 hour with TTL
- Inventory cached separately for quick lookups
- Cache invalidation on updates
- Graceful fallback if Redis unavailable
