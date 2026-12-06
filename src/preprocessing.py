import numpy as np
from imblearn.over_sampling import SMOTENC
from imblearn.pipeline import Pipeline
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.feature_selection import RFE, SelectKBest, chi2, mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler
from sklearn.utils.validation import check_is_fitted

from src.config import N_SPLITS, SEED, TARGET
from src.costs import mutation_costs
from src.data import CLINICAL_FEATURES, GENES


class BudgetSelector(TransformerMixin, BaseEstimator):
    """Conserve les variables cliniques et choisit des gènes dans le budget."""

    def __init__(self, budget=12):
        self.budget = budget

    def fit(self, X, y):
        costs = mutation_costs(X)["cout_relatif"]
        scores = mutual_info_classif(X.loc[:, list(GENES)], y, discrete_features=True)
        order = (scores / costs).sort_values(ascending=False, kind="stable").index
        remaining = self.budget
        self.selected_genes_ = []
        for gene in order:
            if costs[gene] <= remaining:
                self.selected_genes_.append(gene)
                remaining -= costs[gene]
        self.panel_cost_ = self.budget - remaining
        return self

    def transform(self, X):
        check_is_fitted(self, "selected_genes_")
        return X.loc[:, [*CLINICAL_FEATURES, *self.selected_genes_]]


def encoded_mutual_information(X, y):
    # L'âge occupe toujours la première colonne après transformation.
    discrete = np.arange(X.shape[1]) != 0
    return mutual_info_classif(X, y, discrete_features=discrete, random_state=SEED)


def make_pipeline(*, age="none", origin="onehot", balance="none",
                  selection="none", estimator=None, budget=12):
    scaler = {"none": "passthrough", "standard": StandardScaler(), "minmax": MinMaxScaler()}[age]
    prepare = ColumnTransformer(
        [("age", scaler, ["Age_at_diagnosis"])], remainder="passthrough",
        verbose_feature_names_out=False,
    ).set_output(transform="pandas")

    encode_origin = OneHotEncoder(
        handle_unknown="ignore" if origin == "onehot" else "infrequent_if_exist",
        min_frequency=0.02 if origin == "rare" else None,
        sparse_output=False,
    )
    encode = ColumnTransformer([
        ("age", "passthrough", ["Age_at_diagnosis"]),
        ("binary", "passthrough", make_column_selector(pattern=r"^(?!Age_at_diagnosis$|Race$)")),
        ("origin", "drop" if origin == "drop" else encode_origin, ["Race"]),
    ])
    if estimator is None:
        estimator = LogisticRegression(
            max_iter=2000, class_weight="balanced" if balance == "weights" else None
        )
    selectors = {
        "none": "passthrough",
        "chi2": SelectKBest(chi2, k=10),
        "mi": SelectKBest(encoded_mutual_information, k=10),
        "rfe": RFE(LogisticRegression(max_iter=2000), n_features_to_select=10),
        "budget": "passthrough",
    }
    return Pipeline([
        ("budget", BudgetSelector(budget) if selection == "budget" else "passthrough"),
        ("prepare", prepare),
        ("sampling", SMOTENC(categorical_features=["Gender", "Race", *GENES],
                            random_state=SEED) if balance == "smote" else "passthrough"),
        ("encode", encode),
        ("select", selectors[selection]),
        ("model", estimator),
    ])


def validation_folds():
    return StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)


def evaluate_pipeline(train, pipeline):
    return cross_validate(
        pipeline, train.drop(columns=TARGET), train[TARGET],
        cv=validation_folds(), scoring=("recall", "precision", "f1", "roc_auc"),
        error_score="raise",
    )
