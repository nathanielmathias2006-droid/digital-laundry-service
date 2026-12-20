from pathlib import Path
from typing import Optional

from contracts import Customer
from booking_manager import BookingManager
from providers import CommercialLaundromat, MamaFua

DATA_FILE = Path(__file__).with_name("laundry_state.json")
CSV_FILE = Path(__file__).with_name("providers_export.csv")


def seed_manager() -> BookingManager:
    providers = [
        CommercialLaundromat(
            provider_id="CL-01",
            name="CleanHub Juja",
            location="Juja Gate A",
            rate_per_kg=250.0,
            delivery_fee=150.0,
            has_delivery=True,
            is_available=True,
        ),
        CommercialLaundromat(
            provider_id="CL-02",
            name="WashPro Express",
            location="Juja Gate A",
            rate_per_kg=200.0,
            delivery_fee=0.0,
            has_delivery=False,
            is_available=True,
        ),
        MamaFua(
            provider_id="MF-01",
            name="Amina HandWash",
            location="Juja Gate A",
            rate_per_basket=500.0,
            is_available=True,
        ),
        CommercialLaundromat(
            provider_id="CL-03",
            name="Highpoint Suds",
            location="Highpoint",
            rate_per_kg=220.0,
            delivery_fee=120.0,
            has_delivery=True,
            is_available=True,
        ),
    ]
    return BookingManager(providers=providers)

def ask_float(prompt: str, default: str = "") -> Optional[float]:
    raw = input(prompt).strip() or default
    try:
        return float(raw)
    except ValueError:
        print("Please enter a number.")
        return None


def run_cli() -> None:
    manager = seed_manager()
    if DATA_FILE.exists():
        manager.load_from_json(str(DATA_FILE))

    customer = Customer("C-01", "Nathaniel Nyagah", "Juja Gate A", 600.0)

    while True:
        print("\n=== Digital Laundry Service (ETI 2204) ===")
        print("1. Browse & rank available providers")
        print("2. Toggle provider availability")
        print("3. Create booking (locks provider)")
        print("4. Complete booking (unlocks provider)")
        print("5. List bookings")
        print("6. Save JSON & CSV")
        print("0. Exit")

        choice = input("Select option: ").strip()
        if choice == "1":
            loc = input("Location [Juja Gate A]: ").strip() or "Juja Gate A"
            budget = ask_float("Max base rate budget [600]: ", "600")
            if budget is None:
                continue
            cat = input("Category (all / mama_fua / commercial) [all]: ").strip() or "all"
            try:
                ranked = manager.filter_and_rank(loc, budget, cat)
            except ValueError as err:
                print(err)
                continue
            if not ranked:
                print("No matching available providers.")
            for idx, p in enumerate(ranked, 1):
                print(f"{idx}. {p} | Delivery: {p.offers_delivery()} | Rate: {p.base_rate}")
        elif choice == "2":
            pid = input("Provider ID (e.g. CL-01): ").strip()
            prov = next((p for p in manager.providers if p.provider_id == pid), None)
            if not prov:
                print("Provider not found.")
            elif manager.has_active_booking(pid):
                print("This provider has a job in progress. Complete the booking first.")
            else:
                prov.toggle_availability()
                print("Updated:", prov)
        elif choice == "3":
            pid = input("Provider ID to book: ").strip()
            load = ask_float("Load (kg or baskets): ")
            if load is None:
                continue
            bid = f"BK-{len(manager.bookings) + 1:03d}"
            try:
                booking = manager.assign_booking(bid, customer, pid, load)
            except ValueError as err:
                print(err)
                continue
            if booking:
                print("Booked:", booking.summary())
            else:
                print("Unavailable or invalid ID.")
        elif choice == "4":
            bid = input("Booking ID to complete: ").strip()
            booking = next((b for b in manager.bookings if b.booking_id == bid), None)
            if not booking:
                print("Booking not found.")
            else:
                try:
                    booking.complete()
                except ValueError as err:
                    print(err)
                else:
                    print("Completed & unlocked:", booking.summary())
        elif choice == "5":
            for b in manager.bookings:
                print(b.summary())
        elif choice == "6":
            manager.save_to_json(str(DATA_FILE))
            manager.save_providers_csv(str(CSV_FILE))
            print(f"Saved {DATA_FILE.name} and {CSV_FILE.name}")
        elif choice == "0":
            manager.save_to_json(str(DATA_FILE))
            break


if __name__ == "__main__":
    run_cli()