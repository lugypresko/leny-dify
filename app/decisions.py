from typing import Literal

from app.intents import Intent

Decision = Literal["EXECUTE", "CLARIFY", "STORE", "RESPOND"]


def decide(intent: Intent, message: str) -> Decision:
    lowered = message.lower()

    if intent == "memory_write":
        return "STORE"
    if intent == "open_loop_close":
        return "EXECUTE"
    if intent == "open_loop_update":
        return "EXECUTE"
    if intent == "open_loop_create":
        if any(
            token in lowered
            for token in (
                "tomorrow",
                "today",
                "at ",
                "on ",
                "next ",
                "מחר",
                "היום",
                "בשעה",
                "×ž×—×¨",
                "×”×™×•×",
                "×‘×©×¢×”",
            )
        ):
            return "EXECUTE"
        return "CLARIFY"
    return "RESPOND"
