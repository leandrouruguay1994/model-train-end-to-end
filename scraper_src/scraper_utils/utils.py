import pandas as pd
import re

def parse_population(pop_str):
    """
    Convierte strings como "1.5B", "12.9M", "350K" a enteros
    """
    if pd.isna(pop_str):
        return None
    pop_str = pop_str.upper().strip()
    if pop_str.endswith("B"):
        return int(float(pop_str[:-1]) * 1e9)
    elif pop_str.endswith("M"):
        return int(float(pop_str[:-1]) * 1e6)
    elif pop_str.endswith("K"):
        return int(float(pop_str[:-1]) * 1e3)
    else:
        return int(pop_str.replace(",", ""))

