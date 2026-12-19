from decimal import Decimal

import pytest

from apps.providers.models import ProviderTransaction
from apps.reports.models import ReportOrder
from apps.reports.services.builder import ReportBuilder
from apps.reports.services.planner import ReportPlanner
from apps.vehicles.models import VehicleSourceRecord


@pytest.mark.django_db
def test_premium_includes_auction_basic_does_not(demo_user, conflict_vehicle, basic_plan, premium_plan):
    basic_codes = set(
        basic_plan.plan_features.values_list("feature__code", flat=True)
    )
    premium_codes = set(
        premium_plan.plan_features.values_list("feature__code", flat=True)
    )
    assert "auction_history" not in basic_codes
    assert "auction_history" in premium_codes


@pytest.mark.django_db
def test_planner_skips_provider_when_source_exists(
    demo_user, conflict_vehicle, basic_plan, premium_plan
):
    planner = ReportPlanner()

    basic_order = ReportOrder.objects.create(
        user=demo_user,
        vehicle=conflict_vehicle,
        plan=basic_plan,
        customer_price=basic_plan.price,
    )
    planner.execute(basic_order)
    basic_order.refresh_from_db()

    assert basic_order.status == ReportOrder.Status.COMPLETED
    assert basic_order.total_provider_cost == Decimal("5.00")  # NTSA only
    assert VehicleSourceRecord.objects.filter(vehicle=conflict_vehicle).exists()

    premium_order = ReportOrder.objects.create(
        user=demo_user,
        vehicle=conflict_vehicle,
        plan=premium_plan,
        customer_price=premium_plan.price,
    )
    planner.execute(premium_order)
    premium_order.refresh_from_db()

    reused = ProviderTransaction.objects.filter(
        report_order=premium_order, status=ProviderTransaction.Status.REUSED
    )
    purchased = ProviderTransaction.objects.filter(
        report_order=premium_order, status=ProviderTransaction.Status.SUCCESS
    )
    assert reused.exists()
    assert purchased.count() == 1  # QISJ for auction only
    assert purchased.first().provider.code == "qisj"
    assert premium_order.total_provider_cost == Decimal("5.00")


@pytest.mark.django_db
def test_mileage_conflict_surfaces_on_premium(
    demo_user, conflict_vehicle, premium_plan
):
    order = ReportOrder.objects.create(
        user=demo_user,
        vehicle=conflict_vehicle,
        plan=premium_plan,
        customer_price=premium_plan.price,
    )
    ReportPlanner().execute(order)
    report = ReportBuilder().build(order)

    assert report["conflicts"]
    assert report["conflicts"][0]["type"] == "mileage"
    readings = {r["mileage_km"] for r in report["conflicts"][0]["readings"]}
    assert 145000 in readings
    assert 132000 in readings


@pytest.mark.django_db
def test_order_ledger_contribution(demo_user, conflict_vehicle, premium_plan):
    order = ReportOrder.objects.create(
        user=demo_user,
        vehicle=conflict_vehicle,
        plan=premium_plan,
        customer_price=premium_plan.price,
    )
    ReportPlanner().execute(order)
    order.refresh_from_db()

    assert order.contribution == order.customer_price - order.total_provider_cost
    assert order.contribution == Decimal("15.00")  # 25 - 5 - 5
