#!/bin/bash

# Kong API Gateway Setup Script
# This script configures Kong via the Admin API
# It demonstrates programmatic setup of services, routes, and plugins

set -e

# Configuration
KONG_ADMIN_URL="http://localhost:8001"
TIMEOUT=10

echo "Kong Admin API Setup Script"
echo "=============================="
echo "Waiting for Kong Admin API to be ready..."

# Wait for Kong to be ready
for i in {1..30}; do
    if curl -s "${KONG_ADMIN_URL}/status" > /dev/null; then
        echo "Kong Admin API is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "Kong Admin API did not start in time"
        exit 1
    fi
    echo "Waiting... (attempt $i/30)"
    sleep 1
done

echo ""
echo "Setting up Services and Routes"
echo "------------------------------"

# Function to create or update service
create_service() {
    local name=$1
    local url=$2

    echo "Creating/updating service: $name"

    curl -s -X PUT "${KONG_ADMIN_URL}/services/${name}" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"${name}\",
            \"url\": \"${url}\",
            \"connect_timeout\": 10000,
            \"send_timeout\": 60000,
            \"read_timeout\": 60000
        }" | jq '.'
}

# Function to create route
create_route() {
    local service=$1
    local route_name=$2
    local path=$3

    echo "Creating route: $route_name -> $service ($path)"

    curl -s -X POST "${KONG_ADMIN_URL}/services/${service}/routes" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"${route_name}\",
            \"paths\": [\"${path}\"],
            \"strip_path\": true,
            \"preserve_host\": false
        }" | jq '.'
}

# Function to add plugin to route
add_plugin() {
    local service=$1
    local plugin_name=$2
    local config=$3

    echo "Adding plugin $plugin_name to service $service"

    curl -s -X POST "${KONG_ADMIN_URL}/services/${service}/plugins" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"${plugin_name}\",
            \"config\": ${config}
        }" | jq '.'
}

# Create services
create_service "user-service" "http://service-a:80"
create_service "product-service" "http://service-b:80"

echo ""
echo "Setting up Routes"
echo "----------------"

# Create routes for user-service
create_route "user-service" "user-list" "/api/users"
create_route "user-service" "user-detail" "/api/users/{id}"

# Create routes for product-service
create_route "product-service" "product-list" "/api/products"
create_route "product-service" "product-detail" "/api/products/{id}"

echo ""
echo "Setting up Plugins"
echo "------------------"

# Add rate limiting plugin (100 requests per minute)
add_plugin "user-service" "rate-limiting" '{
    "minute": 100,
    "policy": "local",
    "hide_client_headers": false
}'

# Add request logging plugin
add_plugin "user-service" "file-log" '{
    "path": "/var/log/kong/user-service.log"
}'

# Add CORS plugin to user-service
add_plugin "user-service" "cors" '{
    "origins": ["*"],
    "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    "headers": ["Content-Type", "Authorization"],
    "credentials": true,
    "max_age": 3600
}'

# Add stricter rate limiting to product-service (50 req/min)
add_plugin "product-service" "rate-limiting" '{
    "minute": 50,
    "policy": "local"
}'

# Add request transformer to add headers
add_plugin "user-service" "request-transformer" '{
    "add": {
        "headers": ["X-Service:user-service", "X-Timestamp:$(date +%s)"]
    }
}'

echo ""
echo "Setting up Consumers and Credentials"
echo "------------------------------------"

# Create a consumer (API client)
echo "Creating consumer: web-client"
curl -s -X POST "${KONG_ADMIN_URL}/consumers" \
    -H "Content-Type: application/json" \
    -d '{
        "username": "web-client",
        "custom_id": "web-client-001"
    }' | jq '.'

# Add key-auth credential to consumer
echo "Adding API key credential"
curl -s -X POST "${KONG_ADMIN_URL}/consumers/web-client/key-auth" \
    -H "Content-Type: application/json" \
    -d '{
        "key": "super-secret-api-key-12345"
    }' | jq '.'

echo ""
echo "Setting up Upstream and Targets"
echo "-------------------------------"

# Create an upstream (load balancer)
echo "Creating upstream: user-service-lb"
curl -s -X POST "${KONG_ADMIN_URL}/upstreams" \
    -H "Content-Type: application/json" \
    -d '{
        "name": "user-service-lb",
        "algorithm": "round_robin",
        "hash_on": "none"
    }' | jq '.'

# Add targets to upstream
echo "Adding targets to upstream"
curl -s -X POST "${KONG_ADMIN_URL}/upstreams/user-service-lb/targets" \
    -H "Content-Type: application/json" \
    -d '{
        "target": "service-a:80",
        "weight": 100
    }' | jq '.'

echo ""
echo "Verifying Setup"
echo "---------------"

# List all services
echo "Services:"
curl -s "${KONG_ADMIN_URL}/services" | jq '.data[] | {id, name, url}'

# List all routes
echo ""
echo "Routes:"
curl -s "${KONG_ADMIN_URL}/routes" | jq '.data[] | {id, name, paths}'

# Get all consumers
echo ""
echo "Consumers:"
curl -s "${KONG_ADMIN_URL}/consumers" | jq '.data[] | {id, username, custom_id}'

echo ""
echo "=============================="
echo "Setup Complete!"
echo "=============================="
echo ""
echo "Kong API Gateway is running at: http://localhost:8000"
echo "Kong Admin API is at: http://localhost:8001"
echo "Kong Admin Dashboard at: http://localhost:8080"
echo ""
echo "Test endpoints:"
echo "  curl http://localhost:8000/api/users"
echo "  curl http://localhost:8000/api/products"
echo "  curl -H 'apikey: super-secret-api-key-12345' http://localhost:8000/api/users"
echo ""
