import re
import pandas as pd
from ucimlrepo import fetch_ucirepo
from src.config import RAW


def download_raw():
    """Télécharge le jeu UCI et le sauvegarde tel quel dans data/raw/."""
    ds = fetch_ucirepo(id=759)
    df = pd.concat([ds.data.features, ds.data.targets], axis=1)
    RAW.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW / "glioma_raw.csv", index=False)
    return df


def load_raw():
    return pd.read_csv(RAW / "glioma_raw.csv")


def age_to_years(s):
    """'51 years 108 days' -> 51.30 ; gère les formats incomplets."""
    if pd.isna(s) or isinstance(s, (int, float)):
        return s
    y = re.search(r"(\d+)\s*year", s)
    d = re.search(r"(\d+)\s*day", s)
    if not y and not d:
        return None
    return (int(y.group(1)) if y else 0) + (int(d.group(1)) if d else 0) / 365.25