"""
Tests for restocking API endpoints.
"""
import pytest


class TestRestockingRecommendations:
    """Test suite for restocking recommendations endpoint."""

    def test_get_recommendations_returns_200(self, client):
        """Test getting recommendations returns success."""
        response = client.get("/api/restocking/recommendations?budget=10000")
        assert response.status_code == 200

    def test_recommendations_response_structure(self, client):
        """Test response has required top-level fields."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        assert "recommendations" in data
        assert "total_cost" in data
        assert "remaining_budget" in data
        assert "items_excluded" in data
        assert isinstance(data["recommendations"], list)
        assert isinstance(data["total_cost"], (int, float))
        assert isinstance(data["remaining_budget"], (int, float))
        assert isinstance(data["items_excluded"], int)

    def test_recommendation_item_structure(self, client):
        """Test each recommendation has required fields."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        for rec in data["recommendations"]:
            assert "item_sku" in rec
            assert "item_name" in rec
            assert "current_demand" in rec
            assert "forecasted_demand" in rec
            assert "demand_gap" in rec
            assert "unit_cost" in rec
            assert "restock_cost" in rec
            assert "trend" in rec
            assert "period" in rec

    def test_recommendations_sorted_by_demand_gap(self, client):
        """Test recommendations are sorted by demand gap descending."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()
        recs = data["recommendations"]

        if len(recs) > 1:
            for i in range(len(recs) - 1):
                assert recs[i]["demand_gap"] >= recs[i + 1]["demand_gap"]

    def test_recommendations_only_positive_gap(self, client):
        """Test only items with positive demand gap are recommended."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        for rec in data["recommendations"]:
            assert rec["demand_gap"] > 0
            assert rec["forecasted_demand"] > rec["current_demand"]

    def test_recommendations_respects_budget(self, client):
        """Test total cost does not exceed budget."""
        budget = 500
        response = client.get(f"/api/restocking/recommendations?budget={budget}")
        data = response.json()

        assert data["total_cost"] <= budget
        assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test zero budget returns no recommendations."""
        response = client.get("/api/restocking/recommendations?budget=0")
        data = response.json()

        assert len(data["recommendations"]) == 0
        assert data["total_cost"] == 0

    def test_recommendation_unit_cost_positive(self, client):
        """Test all recommendations have positive unit cost from inventory."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        for rec in data["recommendations"]:
            assert rec["unit_cost"] > 0

    def test_restock_cost_calculation(self, client):
        """Test restock_cost equals demand_gap * unit_cost."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        data = response.json()

        for rec in data["recommendations"]:
            expected = rec["demand_gap"] * rec["unit_cost"]
            assert abs(rec["restock_cost"] - expected) < 0.01

    def test_items_excluded_count(self, client):
        """Test items_excluded reflects items that didn't fit the budget."""
        # Use a very large budget to get all items
        response_large = client.get("/api/restocking/recommendations?budget=999999")
        all_count = len(response_large.json()["recommendations"])

        # Use a small budget to exclude some
        response_small = client.get("/api/restocking/recommendations?budget=100")
        small_data = response_small.json()
        included = len(small_data["recommendations"])

        assert small_data["items_excluded"] == all_count - included


class TestRestockingOrders:
    """Test suite for restocking order submission and retrieval."""

    def test_submit_restocking_order(self, client):
        """Test submitting a restocking order returns created order."""
        order_data = {
            "items": [
                {"item_sku": "PSU-501", "item_name": "5V 10A Switching Power Supply", "quantity": 10, "unit_cost": 18.99}
            ],
            "total_cost": 189.90,
            "budget": 500.00
        }
        response = client.post("/api/restocking/orders", json=order_data)
        assert response.status_code == 200

        data = response.json()
        assert "id" in data
        assert "order_number" in data
        assert data["status"] == "Submitted"
        assert "order_date" in data
        assert "expected_delivery" in data
        assert "lead_time_days" in data

    def test_order_number_format(self, client):
        """Test restocking order number starts with RST-."""
        order_data = {
            "items": [{"item_sku": "PSU-501", "item_name": "Test", "quantity": 5, "unit_cost": 18.99}],
            "total_cost": 94.95,
            "budget": 200.00
        }
        response = client.post("/api/restocking/orders", json=order_data)
        data = response.json()

        assert data["order_number"].startswith("RST-")

    def test_order_has_lead_time(self, client):
        """Test submitted order has positive lead time."""
        order_data = {
            "items": [{"item_sku": "PSU-501", "item_name": "Test", "quantity": 5, "unit_cost": 18.99}],
            "total_cost": 94.95,
            "budget": 200.00
        }
        response = client.post("/api/restocking/orders", json=order_data)
        data = response.json()

        assert data["lead_time_days"] > 0

    def test_get_restocking_orders(self, client):
        """Test getting all restocking orders returns a list."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
