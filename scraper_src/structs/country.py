from enum import Enum
from typing import List, Optional

from pydantic import BaseModel

class CountryDetails(BaseModel):
    total_pop: Optional[int]
    rank: Optional[int]
    density: Optional[float]
    annual_growth: Optional[int]
    porcentage_growth: Optional[float]
    birth_per_day: Optional[int]
    death_per_day: Optional[int]
    emigrations_per_day: Optional[int]
    net_change_per_day: Optional[int]
    population_change_2025: Optional[int]

class Country(BaseModel):
    id: int
    name: str
    link: str
    images: List[str]
    details: Optional[CountryDetails] = None
