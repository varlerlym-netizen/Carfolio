"""Seed Carfolio demo providers, plans, features, vehicles, and users."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.providers.adapters.fixtures import CONFLICT_VIN, DEMO_VINS
from apps.providers.models import Provider, ProviderCapability
from apps.reports.models import DataFeature, ReportPlan, ReportPlanFeature
from apps.vehicles.models import Vehicle

User = get_user_model()


FEATURES = [
    {
        "code": "vehicle_identity",
        "name": "Vehicle identity",
        "description": "Make, model, year, VIN",
        "required_data_categories": ["identity"],
    },
    {
        "code": "registration",
        "name": "Registration",
        "description": "Plate and registration status",
        "required_data_categories": ["registration"],
    },
    {
        "code": "mileage",
        "name": "Mileage",
        "description": "Reported odometer readings with sources",
        "required_data_categories": ["mileage"],
    },
    {
        "code": "ownership",
        "name": "Ownership",
        "description": "Ownership summary",
        "required_data_categories": ["ownership"],
    },
    {
        "code": "theft_check",
        "name": "Theft check",
        "description": "Theft / clear status",
        "required_data_categories": ["theft"],
    },
    {
        "code": "auction_history",
        "name": "Auction history",
        "description": "Japanese auction grade and details",
        "required_data_categories": ["auction"],
    },
    {
        "code": "inspection",
        "name": "Inspection",
        "description": "Inspection / roadworthiness notes",
        "required_data_categories": ["inspection"],
    },
    {
        "code": "source_comparison",
        "name": "Source comparison",
        "description": "Highlights conflicts across providers",
        "required_data_categories": ["mileage"],
    },
]

BASIC_FEATURES = [
    "vehicle_identity",
    "registration",
    "mileage",
    "theft_check",
]
PREMIUM_FEATURES = BASIC_FEATURES + [
    "ownership",
    "auction_history",
    "inspection",
    "source_comparison",
]


class Command(BaseCommand):
    help = "Seed demo data for Carfolio interview walkthrough"

    def handle(self, *args, **options):
        ntsa, _ = Provider.objects.update_or_create(
            code="ntsa",
            defaults={
                "name": "Mock NTSA",
                "country": "Kenya",
                "description": "Kenyan registration and ownership (mock)",
                "cost_per_request": Decimal("5.00"),
                "status": Provider.Status.ACTIVE,
            },
        )
        qisj, _ = Provider.objects.update_or_create(
            code="qisj",
            defaults={
                "name": "Mock QISJ",
                "country": "Japan",
                "description": "Japanese auction and inspection (mock)",
                "cost_per_request": Decimal("5.00"),
                "status": Provider.Status.ACTIVE,
            },
        )

        ntsa_caps = [
            ProviderCapability.DataCategory.IDENTITY,
            ProviderCapability.DataCategory.REGISTRATION,
            ProviderCapability.DataCategory.MILEAGE,
            ProviderCapability.DataCategory.OWNERSHIP,
            ProviderCapability.DataCategory.THEFT,
            ProviderCapability.DataCategory.INSPECTION,
        ]
        qisj_caps = [
            ProviderCapability.DataCategory.IDENTITY,
            ProviderCapability.DataCategory.MILEAGE,
            ProviderCapability.DataCategory.AUCTION,
            ProviderCapability.DataCategory.INSPECTION,
        ]
        for cat in ntsa_caps:
            ProviderCapability.objects.update_or_create(
                provider=ntsa, data_category=cat, defaults={"priority": 1}
            )
        for cat in qisj_caps:
            ProviderCapability.objects.update_or_create(
                provider=qisj, data_category=cat, defaults={"priority": 1}
            )

        feature_map = {}
        for spec in FEATURES:
            feat, _ = DataFeature.objects.update_or_create(
                code=spec["code"],
                defaults={
                    "name": spec["name"],
                    "description": spec["description"],
                    "required_data_categories": spec["required_data_categories"],
                },
            )
            feature_map[spec["code"]] = feat

        basic, _ = ReportPlan.objects.update_or_create(
            code="basic",
            defaults={
                "name": "Basic",
                "description": "Identity, registration, mileage, theft check",
                "price": Decimal("10.00"),
                "is_active": True,
                "sort_order": 1,
            },
        )
        premium, _ = ReportPlan.objects.update_or_create(
            code="premium",
            defaults={
                "name": "Premium",
                "description": "Everything in Basic plus auction, ownership, inspection, source comparison",
                "price": Decimal("25.00"),
                "is_active": True,
                "sort_order": 2,
            },
        )

        ReportPlanFeature.objects.filter(plan=basic).delete()
        for code in BASIC_FEATURES:
            ReportPlanFeature.objects.create(plan=basic, feature=feature_map[code])

        ReportPlanFeature.objects.filter(plan=premium).delete()
        for code in PREMIUM_FEATURES:
            ReportPlanFeature.objects.create(plan=premium, feature=feature_map[code])

        for vin, meta in DEMO_VINS.items():
            Vehicle.objects.update_or_create(
                vin=vin,
                defaults={
                    "plate": meta["plate"],
                    "make": meta["make"],
                    "model": meta["model"],
                    "year": meta["year"],
                    "country": "Kenya",
                },
            )

        demo_user, created = User.objects.get_or_create(
            username="demo",
            defaults={
                "email": "demo@carfolio.test",
                "is_staff": False,
            },
        )
        if created:
            demo_user.set_password("demo1234")
            demo_user.save()

        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@carfolio.test",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("admin1234")
            admin_user.save()
        else:
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.set_password("admin1234")
            admin_user.save()

        self.stdout.write(self.style.SUCCESS("Carfolio demo data seeded."))
        self.stdout.write(f"  Conflict VIN (mileage): {CONFLICT_VIN}")
        self.stdout.write("  Demo user: demo / demo1234")
        self.stdout.write("  Admin user: admin / admin1234")
