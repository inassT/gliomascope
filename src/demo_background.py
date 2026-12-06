from src.config import MODELS, TARGET
from src.data import CLINICAL_FEATURES, GENES, split_cohort


def export_background():
    """Construit deux profils synthétiques à partir de résumés d'entraînement."""
    train, _ = split_cohort()
    columns = [*CLINICAL_FEATURES, *GENES]
    profiles = train.groupby(TARGET)[columns].agg(lambda values: values.mode().iloc[0])
    profiles["Age_at_diagnosis"] = train.groupby(TARGET)["Age_at_diagnosis"].median()
    MODELS.mkdir(parents=True, exist_ok=True)
    profiles.to_json(MODELS / "demo_background.json", orient="records", indent=2)


if __name__ == "__main__":
    export_background()
