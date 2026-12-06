import numpy as np
import pandas as pd
import shap

from src.config import SEED


def explain_probabilities(candidate, background, examples):
    """Explique la probabilité GBM avec les variables d'entrée d'origine."""
    columns = list(background.columns)
    if candidate["genes"] is not None:
        columns = ["Gender", "Age_at_diagnosis", "Race", *candidate["genes"]]
    origins = sorted(set(background["Race"]) | set(examples["Race"]))
    origin_codes = {origin: index for index, origin in enumerate(origins)}

    def encode(frame):
        numeric = frame.loc[:, columns].copy()
        numeric["Race"] = numeric["Race"].map(origin_codes)
        return numeric.astype(float)

    def predict(values):
        frame = pd.DataFrame(values, columns=columns)
        frame["Race"] = np.asarray(origins)[frame["Race"].to_numpy(dtype=int)]
        return candidate["estimator"].predict_proba(frame)[:, 1]

    masker = shap.maskers.Independent(encode(background), max_samples=len(background))
    explainer = shap.Explainer(predict, masker, algorithm="permutation", seed=SEED)
    # Plusieurs permutations permettent d'estimer les contributions sur les grands panels.
    values = explainer(encode(examples), max_evals=5 * (2 * len(columns) + 1), silent=True)
    values.display_data = examples.loc[:, columns].to_numpy()
    return values
