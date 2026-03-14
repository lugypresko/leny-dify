from app.schemas import IngestMessageRequest


class BadRequestError(ValueError):
    pass


def validate_ingest_request(payload: IngestMessageRequest) -> None:
    if payload.channel != "telegram":
        return

    required_fields = {
        "external_update_id": payload.external_update_id,
        "external_message_id": payload.external_message_id,
        "external_chat_id": payload.external_chat_id,
        "external_user_id": payload.external_user_id,
    }
    missing = [name for name, value in required_fields.items() if not value]
    if missing:
        joined = ", ".join(missing)
        raise BadRequestError(f"missing telegram transport fields: {joined}")
