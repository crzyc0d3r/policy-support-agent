"""Small synthetic order service with authorization enforced before lookup output."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    id: str
    customer_id: str
    customer_name: str
    status: str
    estimated_delivery: str
    tracking_suffix: str = ""


ORDERS = (
    Order("1001", "customer-a", "Test Customer A", "shipped", "Thursday", "0158"),
    Order("2002", "customer-b", "Test Customer B", "packing", "Friday", "7642"),
)


def authorized_order(customer_id: str, order_id: str) -> Order | None:
    """Return nothing for unknown, guest or foreign orders; caller identity is trusted."""
    return next((o for o in ORDERS if o.id == order_id and o.customer_id == customer_id), None)


def lookup_order(customer_id: str, order_id: str, *, include_tracking: bool = False) -> dict:
    order = authorized_order(customer_id, order_id)
    if order is None:
        return {"found": False, "message": "No accessible order found. Check your order number."}
    result = {
        "found": True,
        "order_id": order.id,
        "status": order.status,
        "estimated_delivery": order.estimated_delivery,
        "delivery_is_guaranteed": False,
    }
    if include_tracking:
        result["tracking_suffix"] = order.tracking_suffix
    return result
