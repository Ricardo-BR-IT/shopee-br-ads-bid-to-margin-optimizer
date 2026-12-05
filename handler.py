import json
import hmac
import hashlib
import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

# Constants for Shopee Brazil Marketplace
COMMISSION_RATE = Decimal("0.14")
FSS_RATE = Decimal("0.06")
TAX_FIXED_BRL = Decimal("3.00")

def _to_dec(val: Any) -> Decimal:
    """Safely convert input to Decimal for financial precision."""
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_net_margin(cogs: float, price: float, fss: bool, fixed_fee: float) -> Dict[str, float]:
    """Calculates the true net margin waterfall for a Shopee BR SKU."""
    cogs_d = _to_dec(cogs)
    price_d = _to_dec(price)
    fixed_d = _to_dec(fixed_fee)
    comm_rate = COMMISSION_RATE + (FSS_RATE if fss else Decimal("0.0"))
    fee_total = (price_d * comm_rate) + fixed_d
    net_profit = price_d - cogs_d - fee_total
    margin_pct = (net_profit / price_d) if price_d > 0 else Decimal("0.0")
    return {"net_profit": float(net_profit), "total_fees": float(fee_total), "margin_pct": float(margin_pct)}

def get_bid_ceiling(price: float, target_margin: float, cogs: float, fss: bool, fixed_fee: float) -> float:
    """Calculates max allowable ad spend per order to maintain target net margin."""
    price_d = _to_dec(price)
    target_d = _to_dec(target_margin)
    cogs_d = _to_dec(cogs)
    fixed_d = _to_dec(fixed_fee)
    comm_rate = COMMISSION_RATE + (FSS_RATE if fss else Decimal("0.0"))
    # Formula: Max Ad Spend = Price - COGS - (Price * Comm) - FixedFee - (Price * TargetMargin)
    max_spend = price_d - cogs_d - (price_d * comm_rate) - fixed_d - (price_d * target_d)
    return float(max(max_spend, Decimal("0.00")))

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes core domain logic for the optimizer."""
    if action == "sync_sku_cost_basis":
        return {"status": "synced", "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(), "data": payload}
    
    if action == "calculate_dynamic_bid_ceiling":
        price = payload.get("price", 100.0)
        ceiling = get_bid_ceiling(
            price, 
            payload.get("target_net_margin_pct", 0.15),
            payload.get("cogs_brl", 45.5),
            payload.get("fss_enabled", True),
            payload.get("fixed_fee_brl", 3.0)
        )
        return {"item_id": payload.get("item_id"), "max_bid_brl": ceiling, "currency": "BRL"}
    
    if action == "push_ad_bid_adjustment":
        token = tenant_ctx.get("access_token")
        return {"status": "pushed" if token else "queued", "remote_sync": bool(token)}
    
    return {"status": "error", "message": f"Unsupported action: {action}"}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Shopee webhooks."""
    valid_events = ["order.created", "order.paid", "invoice.payment_failed", "PAYMENT_OVERDUE"]
    if event_type not in valid_events:
        return {"handled": False, "event_type": event_type}
    
    # Deterministic logic: trigger sync on order events
    if event_type in ["order.paid", "order.created"]:
        execute_action("sync_sku_cost_basis", payload, tenant_ctx)
        
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "shop_id": payload.get("shop_id")
    }

def verify_shopee_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)