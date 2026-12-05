import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def base_tenant():
    return {"access_token": "shopee_test_token_123", "shop_id": 12345678}

def test_sync_sku_cost_basis_invariants():
    """Test sync_sku_cost_basis action with standard payload."""
    payload = {
        "shop_id": 12345678,
        "item_id": 987654321,
        "cogs_brl": 45.5,
        "fss_enabled": True,
        "fixed_fee_brl": 3.0,
        "target_net_margin_pct": 0.15,
        "current_ad_spend_brl": 120.4
    }
    result = execute_action("sync_sku_cost_basis", payload, {})
    
    assert result["status"] == "synced"
    assert result["data"]["item_id"] == 987654321
    assert "timestamp" in result
    assert result["data"]["cogs_brl"] == 45.5

def test_calculate_dynamic_bid_ceiling_edge_cases():
    """Test bid ceiling calculation with various B2B edge cases."""
    # Case: High margin requirement, low price
    payload_low = {"price": 50.0, "target_net_margin_pct": 0.5, "cogs_brl": 10.0}
    res_low = execute_action("calculate_dynamic_bid_ceiling", payload_low, {})
    assert res_low["max_bid_brl"] >= 0.0
    
    # Case: Zero price (should handle gracefully)
    payload_zero = {"price": 0.0, "target_net_margin_pct": 0.1}
    res_zero = execute_action("calculate_dynamic_bid_ceiling", payload_zero, {})
    assert res_zero["max_bid_brl"] == 0.0
    
    # Case: Push adjustment with/without token
    res_push_auth = execute_action("push_ad_bid_adjustment", {}, {"access_token": "valid"})
    res_push_no_auth = execute_action("push_ad_bid_adjustment", {}, {})
    assert res_push_auth["remote_sync"] is True
    assert res_push_no_auth["remote_sync"] is False

def test_handle_webhook_logic(base_tenant):
    """Test webhook classification and processing flow."""
    # Valid event
    payload = {"shop_id": 12345678, "order_id": "ORD-999"}
    res = handle_webhook("order.paid", payload, base_tenant)
    
    assert res["handled"] is True
    assert res["shop_id"] == 12345678
    assert "processed_at" in res
    
    # Invalid event
    res_invalid = handle_webhook("unknown.event", payload, base_tenant)
    assert res_invalid["handled"] is False
    assert res_invalid["event_type"] == "unknown.event"

def test_resilience_and_boundary_values():
    """Test system resilience against malformed inputs and unsupported actions."""
    # Unsupported action
    res_bad_action = execute_action("delete_all_data", {}, {})
    assert res_bad_action["status"] == "error"
    assert "Unsupported" in res_bad_action["message"]
    
    # Missing keys in payload (should use defaults defined in handler)
    res_defaults = execute_action("calculate_dynamic_bid_ceiling", {}, {})
    assert "max_bid_brl" in res_defaults
    assert isinstance(res_defaults["max_bid_brl"], float)
    
    # Extreme values
    payload_extreme = {
        "price": 1_000_000.0,
        "cogs_brl": 0.0,
        "target_net_margin_pct": 0.0,
        "fss_enabled": False
    }
    res_extreme = execute_action("calculate_dynamic_bid_ceiling", payload_extreme, {})
    # 1M - (1M * 0.14) - 3.0 = 859997.0
    assert res_extreme["max_bid_brl"] > 800000.0

def test_webhook_event_types():
    """Verify all allowed event types trigger correctly."""
    allowed = ["order.created", "order.paid", "invoice.payment_failed", "PAYMENT_OVERDUE"]
    for event in allowed:
        res = handle_webhook(event, {"shop_id": 1}, {})
        assert res["handled"] is True, f"Failed to handle allowed event: {event}"