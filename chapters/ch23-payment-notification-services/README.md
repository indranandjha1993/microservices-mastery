# Chapter 23: Payment & Notification Services

## Payment Service

The Payment Service handles payment processing with Stripe integration (mock-able for testing).

**See capstone implementation**: [services/payment-service](/../../capstone/services/payment-service/)

### Features

- **Payment Processing**: Process payments via Stripe API
- **Mock Stripe Client**: Mock implementation for development/testing
- **Transaction Auditing**: Record all payment transactions
- **Payment Refunds**: Process refund requests
- **Event Publishing**: PaymentInitiated, PaymentProcessed, PaymentFailed events
- **Error Handling**: Comprehensive error messages and logging

### Payment API Endpoints

- `POST /api/v1/payments/process`: Process a payment
- `GET /api/v1/payments/{id}`: Get payment details
- `POST /api/v1/payments/{id}/refund`: Refund a payment

## Notification Service

The Notification Service consumes Kafka events and sends notifications to users.

**See capstone implementation**: [services/notification-service](/../../capstone/services/notification-service/)

### Features

- **Event-Driven**: Listens to order and payment events
- **Email Notifications**: Send order confirmations and receipts
- **Template System**: HTML email templates
- **Mock Email Sender**: Mock SMTP for development
- **Async Processing**: Non-blocking event consumption

### Event Handlers

- `order.placed`: Send order confirmation
- `order.confirmed`: Send confirmation update
- `payment.processed`: Send payment receipt
- `order.shipped`: Send shipment notification

### Notification Templates

- `app/templates/order_confirmation.html`: Order confirmation email

## Integration

Both services integrate via Kafka events:

```
Order Service → OrderPlaced event → Notification Service → Email
Payment Service → PaymentProcessed event → Notification Service → Email
```

This decoupling allows services to operate independently while maintaining user notifications.

### Environment Variables

**Payment Service**:
- `DATABASE_URL`: PostgreSQL connection
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka brokers
- `STRIPE_API_KEY`: Stripe API key (mock in dev)

**Notification Service**:
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka brokers
- `SMTP_HOST`: SMTP server address
- `SMTP_PORT`: SMTP port (587 for TLS)
- `ENABLE_EMAIL_SENDING`: Toggle real email sending
