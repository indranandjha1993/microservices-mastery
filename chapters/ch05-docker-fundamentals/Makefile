.PHONY: help build-dev build-prod up up-dev down logs shell clean

help:
	@echo "Docker and Docker Compose commands for microservices"
	@echo ""
	@echo "Development:"
	@echo "  make build-dev    Build development image"
	@echo "  make up-dev       Start with hot reload"
	@echo "  make logs         View application logs"
	@echo "  make shell        Open shell in running container"
	@echo ""
	@echo "Production:"
	@echo "  make build-prod   Build production image"
	@echo "  make up           Start services"
	@echo ""
	@echo "General:"
	@echo "  make down         Stop all services"
	@echo "  make clean        Remove volumes and images"

build-dev:
	@echo "Building development image..."
	docker-compose build --no-cache app

build-prod:
	@echo "Building production image..."
	docker build -f Dockerfile.prod -t app:prod .

up:
	@echo "Starting services (production)..."
	docker-compose up -d
	@echo "Services started. Access at http://localhost:8000"

up-dev:
	@echo "Starting services (development with hot reload)..."
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "Development environment ready. Access at http://localhost:8000"

down:
	@echo "Stopping services..."
	docker-compose down

logs:
	@echo "Tailing application logs..."
	docker-compose logs -f app

shell:
	@echo "Opening shell in running app container..."
	docker-compose exec app /bin/bash

ps:
	@echo "Running services:"
	docker-compose ps

clean:
	@echo "Removing volumes and images..."
	docker-compose down -v
	docker rmi -f app:latest app:prod 2>/dev/null || true

test-app:
	@echo "Testing application endpoints..."
	@sleep 2
	@curl -s http://localhost:8000/health | python -m json.tool
	@echo ""
	@curl -s http://localhost:8000/ready | python -m json.tool
	@echo ""
	@curl -s http://localhost:8000/api/items | python -m json.tool

images:
	@echo "Docker images:"
	docker images | grep -E "app|python"

volumes:
	@echo "Docker volumes:"
	docker volume ls | grep -E "postgres|redis"

network:
	@echo "Docker networks:"
	docker network ls | grep microservices
