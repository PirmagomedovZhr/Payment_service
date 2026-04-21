# Сервис асинхронных платежей

## Что делает
- Принимает платеж (`POST /api/v1/payments`)
- Сохраняет платеж и событие в outbox в одной транзакции
- Публикует событие в `payments.new`
- Consumer обрабатывает платеж (2–5 сек, 90% успех / 10% ошибка)
- Отправляет webhook
- После 3 ошибок сообщение уходит в `payments.dlq`

## Быстрый запуск
```bash
cp .env.example .env
docker compose up --build
```

## Доступы и порты
- `X-API-Key`: `test-api-key-12345` (по умолчанию)
- API: `http://localhost:8000`
- RabbitMQ UI: `http://localhost:15672` (`guest/guest`)
- Postgres: `localhost:5432`

## API
Все эндпоинты требуют `X-API-Key`.

### 1) Создать платеж
```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-api-key-12345" \
  -H "Idempotency-Key: test-key-001" \
  -d '{
    "amount": "150.00",
    "currency": "RUB",
    "description": "Оплата заказа",
    "metadata": {"order_id": "A-1"},
    "webhook_url": "https://example.com/webhook"
  }'
```

Ответ:
```json
{
  "payment_id": "uuid",
  "status": "pending",
  "created_at": "2026-01-01T00:00:00Z"
}
```

### 2) Получить платеж
```bash
curl http://localhost:8000/api/v1/payments/{payment_id} \
  -H "X-API-Key: test-api-key-12345"
```

### Идемпотентность
Один и тот же `Idempotency-Key` вернет тот же платеж, дубликат не создается.
