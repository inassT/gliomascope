import pandas as pd

from src.data import CLINICAL_FEATURES, GENES


def mutation_costs(
    data: pd.DataFrame, rare_cutoff: float = 0.05, common_cutoff: float = 0.15
) -> pd.DataFrame:
    """Calcule les fréquences et les coûts relatifs sur la cohorte fournie."""
    if not 0 <= rare_cutoff <= common_cutoff <= 1:
        raise ValueError("Les seuils doivent être ordonnés et compris entre 0 et 1.")
    mutations = data.loc[:, list(GENES)]
    if mutations.empty or not mutations.isin([0, 1]).to_numpy().all():
        raise ValueError("La grille nécessite des mutations binaires renseignées.")
    frequencies = mutations.mean()
    costs = pd.Series(2, index=frequencies.index)
    costs.loc[frequencies < rare_cutoff] = 3
    costs.loc[frequencies >= common_cutoff] = 1
    return pd.DataFrame({"frequence": frequencies, "cout_relatif": costs}).rename_axis("gene")


def feature_costs(data: pd.DataFrame, **thresholds: float) -> dict[str, int]:
    """Retourne les coûts des variables cliniques et génétiques."""
    costs = dict.fromkeys(CLINICAL_FEATURES, 0)
    costs.update(mutation_costs(data, **thresholds)["cout_relatif"].to_dict())
    return costs
