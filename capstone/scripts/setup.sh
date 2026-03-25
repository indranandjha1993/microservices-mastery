#!/bin/bash
# Setup script for the microservices platform

set -e

echo "Microservices Platform Setup"
echo "============================"

# Check Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "Building Docker images..."
docker-compose build --no-cache

echo "Starting services..."
docker-compose up -d

echo "Waiting for services to be ready..."
sleep 10

echo "Running database migrations..."
# Add migration commands here if needed

echo "Seeding initial data..."
python3 scripts/seed_data.py

echo ""
echo "Setup complete!"
echo ""
echo "Services running:"
echo "- User Service: http://localhost:8001"
echo "- Product Service: http://localhost:8002"
echo "- Order Service: http://localhost:8003"
echo "- Payment Service: http://localhost:8004"
echo "- Notification Service: http://localhost:8005"
echo "- Kong Gateway: http://localhost:8000"
echo ""
echo "View logs: docker-compose logs -f"
echo "Stop services: docker-compose down"
