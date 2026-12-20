from dataclasses import dataclass
from enum import Enum

from providers import ServiceProvider


class BookingStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


@dataclass
class Customer:
    customer_id: str
    name: str
    location: str
    budget_limit: float


@dataclass
class Booking:
    booking_id: str
    customer: Customer
    provider: ServiceProvider
    load: float
    total_cost: float
    status: BookingStatus = BookingStatus.IN_PROGRESS

    def complete(self) -> None:
        if self.status == BookingStatus.COMPLETED:
            raise ValueError(f"Booking {self.booking_id} is already completed.")
        self.status = BookingStatus.COMPLETED
        self.provider.set_availability(True)

    def summary(self) -> str:
        return (
            f"[{self.booking_id}] {self.customer.name} -> {self.provider.name} "
            f"({self.load} units, KES {self.total_cost:.2f}) [{self.status.value}]"
        )