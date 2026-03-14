from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from itertools import count
from typing import TextIO
from urllib import error, request


DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_USER_ID = "cli:local_user"
DEFAULT_CHAT_ID = "cli:session_1"
REQUEST_TIMEOUT_SECONDS = 15


def generate_run_prefix() -> str:
    return datetime.now().strftime("%Y%m%dT%H%M%S%f")[:-3]


def build_payload(message: str, *, run_prefix: str, message_number: int) -> dict[str, str]:
    message_id = f"msg-{run_prefix}-{message_number:04d}"
    update_id = f"upd-{run_prefix}-{message_number:04d}"
    return {
        "user_id": DEFAULT_USER_ID,
        "channel": "cli",
        "message": message,
        "external_user_id": DEFAULT_USER_ID,
        "external_chat_id": DEFAULT_CHAT_ID,
        "external_message_id": message_id,
        "external_update_id": update_id,
    }


def build_payload_for_run(message: str) -> dict[str, str]:
    return build_payload(message, run_prefix=generate_run_prefix(), message_number=1)


def send_message(api_base_url: str, payload: dict[str, str]) -> dict[str, object]:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url=f"{api_base_url.rstrip('/')}/ingest-message",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def format_success_output(body: dict[str, object]) -> str:
    lines = [
        f"response: {body.get('response', '')}",
        f"verdict: {body.get('decision', '')}",
    ]
    if body.get("intent") is not None:
        lines.append(f"intent: {body['intent']}")
    if body.get("interaction_id") is not None:
        lines.append(f"interaction_id: {body['interaction_id']}")
    return "\n".join(lines)


def format_error_output(exc: Exception) -> str:
    if isinstance(exc, error.HTTPError):
        details = exc.read().decode("utf-8", errors="replace")
        return f"request failed: status={exc.code}\n{details}"
    return f"request failed: {exc}"


def run_single(api_base_url: str, message: str, output: TextIO, *, message_number: int = 1) -> int:
    payload = build_payload_for_run(message) if message_number == 1 else build_payload(
        message,
        run_prefix=generate_run_prefix(),
        message_number=message_number,
    )
    try:
        body = send_message(api_base_url, payload)
    except Exception as exc:
        output.write(format_error_output(exc) + "\n")
        return 1

    output.write(format_success_output(body) + "\n")
    return 0


def run_interactive(api_base_url: str, output: TextIO) -> int:
    sequence = count(1)
    run_prefix = generate_run_prefix()
    while True:
        try:
            message = input("lenny> ").strip()
        except EOFError:
            output.write("bye\n")
            return 0

        if not message:
            continue
        if message.lower() in {"exit", "quit"}:
            output.write("bye\n")
            return 0

        payload = build_payload(message, run_prefix=run_prefix, message_number=next(sequence))
        try:
            body = send_message(api_base_url, payload)
        except Exception as exc:
            output.write(format_error_output(exc) + "\n")
            return 1

        output.write(format_success_output(body) + "\n")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Thin smoke client for Lenny Core.")
    parser.add_argument("message", nargs="?", help="Single message to send.")
    parser.add_argument("--interactive", action="store_true", help="Run an interactive loop.")
    parser.add_argument(
        "--api-base-url",
        default=os.getenv("API_BASE_URL", DEFAULT_API_BASE_URL),
        help="Base URL for the Lenny Core API.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    if args.interactive:
        return run_interactive(args.api_base_url, sys.stdout)
    if args.message:
        return run_single(args.api_base_url, args.message, sys.stdout)

    print("Provide a message or use --interactive.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
