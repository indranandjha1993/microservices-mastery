"""
REST Example: Order Service
Service that calls User Service via HTTP/REST.
Demonstrates synchronous inter-service communication.
"""

import httpx
from fastapi import FastAPI, HTTPException
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Order Service", version="1.0.0")

# Configuration
USER_SERVICE_URL = "http://localhost:8000"

# In-memory order storage
orders_db = {}
order_counter = 1


async def get_user_from_service(user_id: int) -> dict:
    """
    Call User Service to get user details.
    Demonstrates service-to-service REST communication.
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{USER_SERVICE_URL}/users/{user_id}",
                timeout=5.0,
            )
            response.raise_for_status()
            logger.info(f"Successfully fetched user {user_id} from User Service")
            return response.json()
    except httpx.TimeoutException:
        logger.error(f"User Service timeout for user {user_id}")
        raise HTTPException(status_code=503, detail="User Service timeout")
    except httpx.HTTPError as e:
        logger.error(f"User Service error: {e}")
        raise HTTPException(status_code=502, detail="User Service unavailable")


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    """Get order by ID."""
    order = orders_db.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.post("/orders")
async def create_order(order_data: dict):
    """
    Create a new order.
    Calls User Service to validate user exists.
    """
    global order_counter

    user_id = order_data.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    # Call User Service to validate user
    logger.info(f"Validating user {user_id} with User Service...")
    user = await get_user_from_service(user_id)

    # Create order
    order = {
        "id": order_counter,
        "user_id": user_id,
        "user_name": user["name"],  # Enriched with user data
        "items": order_data.get("items", []),
        "total": order_data.get("total", 0.0),
        "status": "pending",
    }
    orders_db[order_counter] = order
    order_counter += 1

    logger.info(f"Order {order['id']} created for user {user_id}")
    return order


@app.get("/orders")
async def list_orders():
    """List all orders."""
    return {"orders": list(orders_db.values())}


@app.post("/orders/{order_id}/confirm")
async def confirm_order(order_id: int):
    """
    Confirm an order.
    Calls User Service to get notification preferences.
    """
    order = orders_db.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Get user to retrieve notification preferences
    user = await get_user_from_service(order["user_id"])
    logger.info(f"Retrieved user {user['id']} for order confirmation")

    # Update order status
    order["status"] = "confirmed"
    orders_db[order_id] = order

    return {
        "order": order,
        "notification_sent_to": user["email"],
        "status": "confirmed",
    }


@app.get("/health-check")
async def health_check():
    """
    Check health of Order Service and its dependencies.
    """
    order_service_healthy = True

    # Check User Service health
    user_service_healthy = False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{USER_SERVICE_URL}/health")
            user_service_healthy = response.status_code == 200
    except Exception as e:
        logger.error(f"User Service health check failed: {e}")

    return {
        "order_service": "healthy" if order_service_healthy else "unhealthy",
        "user_service": "healthy" if user_service_healthy else "unhealthy",
        "overall_status": "healthy" if (order_service_healthy and user_service_healthy) else "degraded",
    }


if __name__ == "__main__":
    print("Starting Order Service on port 8001...")
    print(f"User Service URL: {USER_SERVICE_URL}")
    uvicorn.run(app, host="0.0.0.0", port=8001)
