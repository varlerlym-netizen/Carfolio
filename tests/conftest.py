import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.reports.models import ReportPlan
from apps.vehicles.models import Vehicle

User = get_user_model()


@pytest.fixture
def demo_db(db):
    call_command("seed_demo")


@pytest.fixture
def demo_user(demo_db):
    return User.objects.get(username="demo")


@pytest.fixture
def basic_plan(demo_db):
    return ReportPlan.objects.get(code="basic")


@pytest.fixture
def premium_plan(demo_db):
    return ReportPlan.objects.get(code="premium")


@pytest.fixture
def conflict_vehicle(demo_db):
    return Vehicle.objects.get(vin="JTDBR32E520019999")
