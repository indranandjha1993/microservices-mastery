# Chapter 1: Why Microservices?

## Overview

This chapter introduces the core concepts of microservices architecture and compares it against the traditional monolithic approach. You'll understand the benefits, challenges, and when to choose each architecture.

## Key Concepts

- **Monolithic Architecture**: Single deployable unit containing all application logic
- **Microservices Architecture**: Collection of loosely-coupled, independently deployable services
- **Trade-offs**: Complexity vs scalability, consistency vs availability, development speed vs operational overhead
- **Decision Criteria**: Team size, scalability needs, organizational structure, deployment frequency

## Files in This Chapter

### 1. `monolith_example.py`
A simple Flask-based e-commerce monolith that handles users, orders, and products in a single application. Demonstrates:
- All business logic in one codebase
- Shared database
- Tight coupling between domains
- Difficulty in independent scaling

**Run it:**
```bash
pip install flask
python monolith_example.py
```

Then visit `http://localhost:5000/docs`

### 2. `microservice_comparison.py`
The same business logic split into three separate FastAPI services:
- User Service (manages user accounts)
- Product Service (manages inventory)
- Order Service (manages orders, calls User and Product services)

Demonstrates:
- Loose coupling between domains
- Independent scaling possibilities
- Need for inter-service communication
- Complexity in coordinating operations

**Run all services:**
```bash
pip install fastapi uvicorn httpx
# Terminal 1
python microservice_comparison.py --service user

# Terminal 2
python microservice_comparison.py --service product

# Terminal 3
python microservice_comparison.py --service order
```

Then visit:
- User Service: `http://localhost:8001/docs`
- Product Service: `http://localhost:8002/docs`
- Order Service: `http://localhost:8003/docs`

### 3. `decision_matrix.py`
An interactive CLI tool that asks about your project characteristics and recommends whether a monolith or microservices architecture is more suitable.

**Run it:**
```bash
python decision_matrix.py
```

## Questions to Consider

1. How many developers will work on this project? (Monolith: 1-10, Microservices: 10+)
2. Do you need to scale different parts independently? (Monolith: No, Microservices: Yes)
3. How often do you deploy? (Monolith: Daily-Weekly, Microservices: Multiple times daily)
4. Do you have DevOps expertise? (Monolith: Can be minimal, Microservices: Highly recommended)
5. Is your domain naturally decomposable? (Monolith: Not required, Microservices: Essential)

## Key Takeaways

- **Start with a monolith** if you're uncertain about domain boundaries or have a small team
- **Move to microservices** when you have clear domain separation, team structure demands it, or scaling requirements force it
- **Architecture is an evolutionary decision**, not something decided upfront for all time
- **Tools and infrastructure** (Docker, Kubernetes, observability) are mandatory when running microservices at scale
