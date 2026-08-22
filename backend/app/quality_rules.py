"""
Rule-based checks that complement the ML models. Real QA workflows
(like reviewing chatbot conversations at scale) combine statistical
models with explicit business rules, since rules catch obvious issues
the model wasn't trained on and give explainable reasons alongside a
prediction.
"""
import re

GENERIC_PHRASES = [
    "i don't understand",
    "try again later",
    "can't help",
    "cannot help",
    "please refer to our website",
    "i don't have access to that information",
    "can you rephrase",
]

RESOLUTION_HINTS = [
    "refund", "reset", "updated", "cancelled", "canceled", "replacement",
    "resolved", "fixed", "sent", "confirm", "scheduled", "restored",
]


def flag_issues(customer_message: str, bot_response: str, response_time_seconds: float = None):
    issues = []
    lower = bot_response.lower()

    if any(p in lower for p in GENERIC_PHRASES):
        issues.append({
            "code": "generic_unhelpful_response",
            "detail": "Response uses a generic/deflecting phrase instead of addressing the specific issue.",
        })

    if len(bot_response.split()) < 8:
        issues.append({
            "code": "too_short",
            "detail": "Response is unusually short for the complexity of the request.",
        })

    if not any(h in lower for h in RESOLUTION_HINTS):
        issues.append({
            "code": "no_clear_resolution",
            "detail": "Response does not contain language indicating the issue was actually resolved.",
        })

    if response_time_seconds is not None and response_time_seconds > 45:
        issues.append({
            "code": "slow_response",
            "detail": f"Response took {response_time_seconds:.0f}s, above the 45s target.",
        })

    if re.search(r"\b(transfer|specialist|human agent)\b", lower):
        issues.append({
            "code": "escalated",
            "detail": "Conversation was escalated rather than resolved by the bot.",
        })

    return issues
