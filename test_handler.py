import pytest
from decimal import Decimal
from handler import (
    execute_action,
    handle_webhook,
    validate_cnpj,
    calculate_ml_fees,
    estimate_freight_deduction,
    calculate_tax_obligation,
    DEFAULT_PAYLOAD,
    PRODUCT_NAME
)


def test_execute_action_default_payload():
    """Test 1: Default sample payload execution on primary action."""
    tenant_ctx = {"tenant_id": "tenant_abc", "access_token": "fake_token_123"}
    result = execute_action("calculate_true_net_margin", DEFAULT_PAYLOAD, tenant_ctx)

    assert result["product"] == PRODUCT_NAME
    assert result["action_executed"] == "calculate_true_net_margin"
    assert result["api_sync_status"] == "live_token_verified"
    assert result["status"] == "success"

    metrics = result["metrics"]
    assert metrics["sale_price"] == 149.90
    assert metrics["cogs"] == 59.96  # 40% of 149.9
    assert isinstance(metrics["net_profit"], float)
    assert isinstance(metrics["net_margin_percentage"], float)

    breakdown = result["breakdown"]
    assert breakdown["marketplace_fees"]["listing_type"] == "gold_pro"
    assert breakdown["marketplace_fees"]["commission_rate"] == 0.19
    assert breakdown["mercado_envios"]["shipping_mode"] == "fulfillment"
    assert breakdown["tax_obligation"]["tax_regime"] == "simples_nacional"


def test_execute_action_secondary_actions():
    """Test 2: Secondary actions and custom payload edge cases."""
    payload = {
        "item_id": "MLB987654321",
        "listing_type": "gold",
        "sale_price": 45.00,
        "shipping_mode": "flex",
        "tax_regime": "lucro_presumido",
        "simulate_reprice": False
    }
    tenant_ctx = {"tenant_id": "tenant_xyz"}

    # Test audit_mercado_envios_freight_deductions
    res_freight = execute_action("audit_mercado_envios_freight_deductions", payload, tenant_ctx)
    assert res_freight["action_executed"] == "audit_mercado_envios_freight_deductions"
    assert res_freight["metrics"]["sale_price"] == 45.00
    assert res_freight["reprice_guard"] == {}

    # Test reconcile_payout_tax_compliance with Lucro Presumido
    res_tax = execute_action("reconcile_payout_tax_compliance", payload, tenant_ctx)
    assert res_tax["action_executed"] == "reconcile_payout_tax_compliance"
    tax_obj = res_tax["breakdown"]["tax_obligation"]
    assert tax_obj["tax_regime"] == "lucro_presumido"
    assert tax_obj["effective_tax_rate"] == 0.1425


def test_handle_webhook_integration():
    """Test 3: handle_webhook with Mercado Livre webhook event payload."""
    webhook_payload = {
        "resource": {
            "id": "MLB111222333",
            "total_amount": 250.00,
            "shipping_mode": "fulfillment"
        },
        "user_id": 98765432
    }
    tenant_ctx = {"tenant_id": "tenant_webhook_test"}

    response = handle_webhook("orders/paid", webhook_payload, tenant_ctx)

    assert response["handled"] is True
    assert response["event_type"] == "orders/paid"
    assert response["normalized_event"] == "orders/paid"
    assert response["tenant_id"] == "tenant_webhook_test"
    assert "audit_result" in response
    assert response["audit_result"]["metrics"]["sale_price"] == 250.00
    assert response["audit_result"]["status"] == "success"


def test_boundary_and_invalid_values():
    """Test 4: Boundary, zero, invalid values, and helper resilience."""
    # Zero sale price
    zero_payload = {
        "item_id": "MLB000000000",
        "sale_price": 0.0,
        "shipping_mode": "standard",
        "tax_regime": "simples"
    }
    res_zero = execute_action("calculate_true_net_margin", zero_payload, {})
    assert res_zero["metrics"]["sale_price"] == 0.00
    assert res_zero["metrics"]["net_margin_percentage"] == 0.00

    # Low sale price triggering fixed tariff (< 50.0)
    low_price_payload = {
        "sale_price": 45.00,
        "listing_type": "gold"
    }
    fees_low = calculate_ml_fees("gold", Decimal("45.00"))
    assert fees_low["fixed_tariff"] == 5.00

    # Mid sale price triggering fixed tariff (between 50.0 and 79.0)
    mid_price_payload = {
        "sale_price": 60.00,
        "listing_type": "gold"
    }
    fees_mid = calculate_ml_fees("gold", Decimal("60.00"))
    assert fees_mid["fixed_tariff"] == 6.00

    # Invalid payload input type raises ValueError
    try:
        execute_action("calculate_true_net_margin", "not_a_dict", {})
        assert False, "Expected ValueError for non-dict payload"
    except ValueError as e:
        assert str(e) == "Payload must be a valid dictionary."

    # CNPJ validation checks
    assert validate_cnpj("00.000.000/0001-91") is True
    assert validate_cnpj("11.111.111/1111-11") is False
    assert validate_cnpj("invalid_cnpj") is False

    # Unknown webhook event falls back to default action
    fallback_res = handle_webhook("unknown.event.type", DEFAULT_PAYLOAD, {"tenant_id": "t1"})
    assert fallback_res["handled"] is True
    assert fallback_res["audit_result"]["action_executed"] == "calculate_true_net_margin"