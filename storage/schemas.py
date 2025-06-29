from pydantic import BaseModel

class CountryFeatures(BaseModel):
    total_population: int
    density: float
    annual_growth: int
    porcentage_growth: float
    birth_per_day: int
    death_per_day: int
    emigrations_per_day: int
    net_change_per_day: int
    population_change_2025: int


    