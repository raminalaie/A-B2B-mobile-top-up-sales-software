# معماری سیستم

## نمای کلی


```
┌─────────────────────────────────────┐
│         API Layer (REST)            │
│  - Views (DRF)                      │
│  - Serializers                      │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Service Layer                  │
│  - WalletService                    │
│  - Business Logic                   │
│  - Transaction Management           │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Data Layer                     │
│  - Models (Django ORM)              │
│  - Database (PostgreSQL)            │
└─────────────────────────────────────┘
```

## Testing

### Unit Tests
- تست API ها
- تست Serializers
- تست Services

### Integration Tests
- تست کامل workflow
- تست concurrent operations
- تست همخوانی حسابداری

### Management Command Tests
- Case Test: تست ساده
- Thread Test: تست موازی با threading
- Process Test: تست موازی با multiprocessing

