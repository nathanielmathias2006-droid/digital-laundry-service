class ServiceProvider:
    def __init__(self, provider_id: str, name: str, location: str, base_rate: float, is_available: bool = True):
        self._provider_id = provider_id
        self._name = name
        self._location = location
        self._base_rate = base_rate
        self._is_available = is_available

    @property
    def provider_id(self) -> str:
        return self._provider_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def location(self) -> str:
        return self._location

    @property
    def base_rate(self) -> float:
        return self._base_rate

    @property
    def is_available(self) -> bool:
        return self._is_available

    def toggle_availability(self) -> None:
        self._is_available = not self._is_available

    def set_availability(self, available: bool) -> None:
        self._is_available = bool(available)

    def offers_delivery(self) -> bool:
        return False

    def calculate_cost(self, load: float) -> float:
        raise NotImplementedError("Subclasses must implement calculate_cost().")

    def __str__(self) -> str:
        status = "Available" if self._is_available else "Busy"
        return f"[{self._provider_id}] {self._name} ({self._location}) - {status}"


class MamaFua(ServiceProvider):
    def __init__(
        self,
        provider_id: str,
        name: str,
        location: str,
        rate_per_basket: float,
        on_site_service: bool = True,
        is_available: bool = True,
    ):
        super().__init__(provider_id, name, location, rate_per_basket, is_available)
        self.rate_per_basket = rate_per_basket
        self.on_site_service = on_site_service

    def offers_delivery(self) -> bool:
        return False

    def calculate_cost(self, baskets: float) -> float:
        if baskets < 0:
            raise ValueError("Number of baskets cannot be negative.")
        return baskets * self.rate_per_basket


class CommercialLaundromat(ServiceProvider):
    def __init__(
        self,
        provider_id: str,
        name: str,
        location: str,
        rate_per_kg: float,
        delivery_fee: float = 0.0,
        has_delivery: bool = False,
        is_available: bool = True,
    ):
        super().__init__(provider_id, name, location, rate_per_kg, is_available)
        self.rate_per_kg = rate_per_kg
        self.delivery_fee = delivery_fee
        self.has_delivery = has_delivery

    def offers_delivery(self) -> bool:
        return self.has_delivery

    def calculate_cost(self, weight_kg: float) -> float:
        if weight_kg < 0:
            raise ValueError("Weight in kg cannot be negative.")
        cost = weight_kg * self.rate_per_kg
        if self.has_delivery:
            cost += self.delivery_fee
        return cost