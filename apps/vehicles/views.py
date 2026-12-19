from django.shortcuts import redirect, render
from django.views import View

from apps.providers.adapters.fixtures import DEMO_VINS
from apps.vehicles.models import Vehicle
from apps.vehicles.vin import is_valid_vin, normalize_vin


class HomeView(View):
    def get(self, request):
        return render(
            request,
            "home.html",
            {
                "sample_vins": list(DEMO_VINS.keys()),
                "conflict_vin": "JTDBR32E520019999",
            },
        )


class VehicleSearchView(View):
    def get(self, request):
        raw = request.GET.get("vin", "")
        vin = normalize_vin(raw)
        if not vin:
            return redirect("home")
        if not is_valid_vin(vin):
            return render(
                request,
                "vehicles/search_invalid.html",
                {"vin": vin},
                status=400,
            )

        vehicle = Vehicle.objects.filter(vin=vin).first()
        demo_meta = DEMO_VINS.get(vin)
        preview = {
            "vin": vin,
            "make": (vehicle.make if vehicle else None) or (demo_meta or {}).get("make", ""),
            "model": (vehicle.model if vehicle else None)
            or (demo_meta or {}).get("model", ""),
            "year": (vehicle.year if vehicle else None) or (demo_meta or {}).get("year"),
            "plate": (vehicle.plate if vehicle else None)
            or (demo_meta or {}).get("plate", ""),
            "known": bool(vehicle or demo_meta),
        }
        return render(
            request,
            "vehicles/preview.html",
            {
                "preview": preview,
                "vehicle": vehicle,
            },
        )
