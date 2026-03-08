"""
REST Example: User Service
Simple FastAPI service that exposes a REST API.
"""

from fastapi import FastAPI
import uvicorn

app = FastAPI(title="User Service", version="1.0.0")


# In-memory user storage
users_db = {
    1: {"id": 1, "name": "Alice", "email": "alice@example.com"},
    2: {"id": 2, "name": "Bob", "email": "bob@example.com"},
    3: {"id": 3, "name": "Charlie", "email": "charlie@example.com"},
}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/users/{user_id}")
async def get_user(user_id: int):
    """Get user by ID."""
    user = users_db.get(user_id)
    if not user:
        return {"error": f"User {user_id} not found"}, 404
    return user


@app.get("/users")
async def list_users():
    """List all users."""
    return {"users": list(users_db.values())}


@app.post("/users")
async def create_user(user_data: dict):
    """Create a new user."""
    user_id = max(users_db.keys()) + 1
    user = {
        "id": user_id,
        "name": user_data.get("name"),
        "email": user_data.get("email"),
    }
    users_db[user_id] = user
    return user


if __name__ == "__main__":
    print("Starting User Service on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
