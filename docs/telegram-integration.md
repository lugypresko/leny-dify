# Telegram Integration Status

Telegram is no longer intended to hit FastAPI directly in the primary live path.

Target live path:

```text
Telegram -> Dify Telegram Trigger -> FastAPI /ingest-message -> Postgres
```

## FastAPI Responsibility

FastAPI remains the only owner of:

- request validation
- dedupe
- intent classification
- decisions
- DB writes
- DB reads

## Dify Responsibility

Dify is an adapter only.

It should:

- receive Telegram updates through the official Telegram Trigger plugin
- map trigger fields into the `/ingest-message` request
- return `response` from FastAPI back to Telegram

It must not:

- dedupe
- decide
- write directly to the application database

## Direct Webhook Endpoint

`POST /telegram/webhook` still exists only as a local fallback/testing path.

It is not the preferred production architecture anymore.

## Required Telegram Metadata For `/ingest-message`

When `channel = telegram`, FastAPI requires:

- `external_update_id`
- `external_message_id`
- `external_chat_id`
- `external_user_id`

Internal user mapping remains:

```text
telegram:{external_user_id}
```

## “Telegram Connected” Definition

Do not claim `Telegram connected` until:

1. Dify Telegram Trigger is configured successfully
2. Dify sends the full Telegram envelope metadata into `/ingest-message`
3. FastAPI processes the request and dedupes correctly
4. DB side effects are correct
5. Telegram receives the reply
6. the Dify-driven E2E checklist is filled with real results
