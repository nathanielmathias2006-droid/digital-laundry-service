import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from contracts import (
    Booking,
    BookingStatus,
    Customer,
)
from providers import (
    CommercialLaundromat,
    MamaFua,
    ServiceProvider,
)


@dataclass
class BookingManager:
    providers: List[ServiceProvider] = field(default_factory=list)
    bookings: List[Booking] = field(default_factory=list)

    def filter_and_rank(
        self,
        location: str,
        max_budget: float,
        category: str = "all",
    ) -> List[ServiceProvider]:
        target_loc = location.strip().lower()
        cat = category.strip().lower()
        if cat not in ("all", "mama_fua", "commercial"):
            raise ValueError("Category must be all, mama_fua or commercial.")

        filtered: List[ServiceProvider] = []
        for provider in self.providers:
            if not provider.is_available:
                continue
            if provider.location.strip().lower() != target_loc:
                continue
            if provider.base_rate > max_budget:
                continue

            if cat == "mama_fua" and not isinstance(provider, MamaFua):
                continue
            if cat == "commercial" and not isinstance(provider, CommercialLaundromat):
                continue

            filtered.append(provider)

        return sorted(
            filtered,
            key=lambda p: (not p.offers_delivery(), p.base_rate),
        )

    def assign_booking(
        self,
        booking_id: str,
        customer: Customer,
        provider_id: str,
        load: float,
    ) -> Optional[Booking]:
        if load <= 0:
            raise ValueError("Load must be greater than zero.")

        provider = next(
            (p for p in self.providers if p.provider_id == provider_id),
            None,
        )
        if provider is None or not provider.is_available:
            return None

        total_cost = provider.calculate_cost(load)
        provider.set_availability(False)

        booking = Booking(
            booking_id=booking_id,
            customer=customer,
            provider=provider,
            load=load,
            total_cost=total_cost,
            status=BookingStatus.IN_PROGRESS,
        )
        self.bookings.append(booking)
        return booking

    def has_active_booking(self, provider_id: str) -> bool:
        return any(
            b.provider.provider_id == provider_id
            and b.status == BookingStatus.IN_PROGRESS
            for b in self.bookings
        )

    def save_to_json(self, path: str) -> None:
        payload = {
            "providers": [self._serialize_provider(p) for p in self.providers],
            "bookings": [
                {
                    "booking_id": b.booking_id,
                    "customer": {
                        "customer_id": b.customer.customer_id,
                        "name": b.customer.name,
                        "location": b.customer.location,
                        "budget_limit": b.customer.budget_limit,
                    },
                    "provider_id": b.provider.provider_id,
                    "load": b.load,
                    "total_cost": b.total_cost,
                    "status": b.status.value,
                }
                for b in self.bookings
            ],
        }
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load_from_json(self, path: str) -> None:
        file_path = Path(path)
        if not file_path.exists():
            return

        payload = json.loads(file_path.read_text(encoding="utf-8"))
        self.providers = [
            self._deserialize_provider(item) for item in payload.get("providers", [])
        ]

        provider_map = {p.provider_id: p for p in self.providers}
        loaded_bookings: List[Booking] = []
        for item in payload.get("bookings", []):
            prov = provider_map.get(item["provider_id"])
            if prov is None:
                continue
            cust_data = item["customer"]
            customer = Customer(
                customer_id=cust_data["customer_id"],
                name=cust_data["name"],
                location=cust_data["location"],
                budget_limit=float(cust_data["budget_limit"]),
            )
            loaded_bookings.append(
                Booking(
                    booking_id=item["booking_id"],
                    customer=customer,
                    provider=prov,
                    load=float(item["load"]),
                    total_cost=float(item["total_cost"]),
                    status=BookingStatus(item["status"]),
                )
            )
        self.bookings = loaded_bookings

    def save_providers_csv(self, path: str) -> None:
        fieldnames = [
            "provider_type",
            "provider_id",
            "name",
            "location",
            "base_rate",
            "is_available",
            "rate_per_basket",
            "on_site_service",
            "rate_per_kg",
            "has_delivery",
            "delivery_fee",
        ]
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for p in self.providers:
                row = self._serialize_provider(p)
                writer.writerow({k: row.get(k, "") for k in fieldnames})

    @staticmethod
    def _serialize_provider(provider: ServiceProvider) -> dict:
        base = {
            "provider_id": provider.provider_id,
            "name": provider.name,
            "location": provider.location,
            "base_rate": provider.base_rate,
            "is_available": provider.is_available,
        }
        if isinstance(provider, MamaFua):
            return {
                **base,
                "provider_type": "mama_fua",
                "rate_per_basket": provider.rate_per_basket,
                "on_site_service": provider.on_site_service,
            }
        if isinstance(provider, CommercialLaundromat):
            return {
                **base,
                "provider_type": "commercial",
                "rate_per_kg": provider.rate_per_kg,
                "has_delivery": provider.has_delivery,
                "delivery_fee": provider.delivery_fee,
            }
        raise TypeError(f"Unsupported provider type: {type(provider).__name__}")

    @staticmethod
    def _deserialize_provider(data: dict) -> ServiceProvider:
        ptype = data["provider_type"]
        if ptype == "mama_fua":
            return MamaFua(
                provider_id=data["provider_id"],
                name=data["name"],
                location=data["location"],
                rate_per_basket=float(data.get("rate_per_basket", data["base_rate"])),
                on_site_service=bool(data.get("on_site_service", True)),
                is_available=bool(data["is_available"]),
            )
        if ptype == "commercial":
            return CommercialLaundromat(
                provider_id=data["provider_id"],
                name=data["name"],
                location=data["location"],
                rate_per_kg=float(data.get("rate_per_kg", data["base_rate"])),
                delivery_fee=float(data.get("delivery_fee", 0.0)),
                has_delivery=bool(data.get("has_delivery", False)),
                is_available=bool(data["is_available"]),
            )
        raise ValueError(f"Unknown provider_type: {ptype}")