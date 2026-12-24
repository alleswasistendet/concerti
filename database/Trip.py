from dataclasses import dataclass


@dataclass
class Trip:
    location: str
    start_date: str
    end_date: str


@dataclass
class TripExpense:
    category: str
    price: float
