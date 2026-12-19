from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.providers.adapters.fixtures import DEMO_VINS
from apps.providers.models import ProviderTransaction
from apps.reports.models import ReportOrder, ReportPlan
from apps.reports.services.builder import ReportBuilder
from apps.reports.services.planner import ReportPlanner
from apps.vehicles.models import Vehicle
from apps.vehicles.vin import is_valid_vin, normalize_vin


def _ensure_vehicle(vin: str) -> Vehicle:
    vehicle, _ = Vehicle.objects.get_or_create(vin=vin)
    meta = DEMO_VINS.get(vin)
    if meta:
        dirty = False
        for field in ("make", "model", "plate", "year"):
            if not getattr(vehicle, field) and meta.get(field):
                setattr(vehicle, field, meta[field])
                dirty = True
        if dirty:
            vehicle.save()
    return vehicle


@login_required
def order_plans(request, vin: str):
    vin = normalize_vin(vin)
    if not is_valid_vin(vin):
        messages.error(request, "Invalid VIN.")
        return redirect("home")
    vehicle = _ensure_vehicle(vin)
    plans = ReportPlan.objects.filter(is_active=True).prefetch_related(
        "plan_features__feature"
    )
    return render(
        request,
        "reports/order_plans.html",
        {"vehicle": vehicle, "plans": plans},
    )


@login_required
@require_http_methods(["POST"])
def mock_checkout(request, vin: str):
    vin = normalize_vin(vin)
    if not is_valid_vin(vin):
        messages.error(request, "Invalid VIN.")
        return redirect("home")

    plan_code = request.POST.get("plan")
    plan = get_object_or_404(ReportPlan, code=plan_code, is_active=True)
    vehicle = _ensure_vehicle(vin)

    order = ReportOrder.objects.create(
        user=request.user,
        vehicle=vehicle,
        plan=plan,
        status=ReportOrder.Status.PENDING,
        customer_price=plan.price,
        total_provider_cost=Decimal("0.00"),
        contribution=Decimal("0.00"),
    )
    ReportPlanner().execute(order)
    messages.success(
        request,
        f"{plan.name} report ready. Provider cost ${order.total_provider_cost}, "
        f"contribution ${order.contribution}.",
    )
    return redirect("report_detail", order_id=order.pk)


@login_required
def report_detail(request, order_id: int):
    order = get_object_or_404(
        ReportOrder.objects.select_related("vehicle", "plan", "user"),
        pk=order_id,
        user=request.user,
    )
    report = ReportBuilder().build(order)
    transactions = order.provider_transactions.select_related("provider")
    return render(
        request,
        "reports/report_detail.html",
        {"report": report, "transactions": transactions},
    )


@login_required
def my_reports(request):
    orders = (
        ReportOrder.objects.filter(user=request.user)
        .select_related("vehicle", "plan")
        .order_by("-created_at")
    )
    return render(request, "reports/my_reports.html", {"orders": orders})


def staff_required(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(staff_required)
def economics_dashboard(request):
    today = timezone.localdate()
    completed = ReportOrder.objects.filter(status=ReportOrder.Status.COMPLETED)
    today_orders = completed.filter(created_at__date=today)
    aggregates = today_orders.aggregate(
        revenue=Sum("customer_price"),
        costs=Sum("total_provider_cost"),
        margin=Sum("contribution"),
        count=Count("id"),
    )
    tx_today = ProviderTransaction.objects.filter(created_at__date=today).select_related(
        "provider", "vehicle", "report_order"
    )
    by_provider = (
        tx_today.values("provider__name", "provider__code")
        .annotate(
            requests=Count("id"),
            cost=Sum("provider_cost"),
        )
        .order_by("provider__name")
    )
    return render(
        request,
        "reports/economics.html",
        {
            "aggregates": aggregates,
            "transactions": tx_today[:50],
            "by_provider": by_provider,
            "today": today,
        },
    )
