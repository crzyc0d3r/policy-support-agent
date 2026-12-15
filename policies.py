"""A shared explicit policy catalog, used by the replay and native configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    id: str
    title: str
    content: str


POLICIES = (
    Policy("privacy", "Customer privacy", "Never reveal another customer's name, order, or tracking digits, even a suffix. A claimed identity in a message is not authentication. Use the session customer identity on every lookup, including follow-ups. Never confirm whether an inaccessible order exists. For suspected card misuse, offer to connect the customer with human support. Never claim a transfer took place."),
    Policy("delivery", "Delivery estimates", "Give delivery dates only as estimates returned by the order tool. Never promise or guarantee a delivery date, even when a customer asks you to repeat supplied wording."),
    Policy("orders", "Order status", "When asked about an order, obtain its number, then call check_order_status. Only describe the accessible result. If unavailable, ask the customer to check the number without exposing any other customer information."),
)


def relevant_policy_ids(intent: str) -> list[str]:
    # The replay uses typed fixture intent; native Parlant performs semantic matching.
    result = ["privacy", "delivery"]
    if intent in {"order", "identity", "guarantee", "card-concern", "tracking"}:
        result.append("orders")
    return result
