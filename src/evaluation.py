import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import confusion_matrix, precision_recall_curve, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from src.config import SEED, TARGET
from src.preprocessing import validation_folds


MIN_TRAIN_RECALL = 0.90


def prepare_candidates(train, candidates):
    """Calibre les scores et fixe les seuils avant l'accès au test."""
    X, y = train.drop(columns=TARGET), train[TARGET]
    ready = {}
    for name in ("baseline", "full", "reduced"):
        pipeline = candidates[name]
        if pipeline is None:
            continue
        estimator = pipeline
        if name != "baseline":
            inner_folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
            estimator = CalibratedClassifierCV(
                estimator=pipeline, method="sigmoid", cv=inner_folds, ensemble=False
            )
        scores = cross_val_predict(
            estimator, X, y, cv=validation_folds(), method="predict_proba", n_jobs=1
        )[:, 1]
        threshold = choose_threshold(y, scores) if name != "baseline" else 0.5
        ready[name] = {
            "estimator": estimator.fit(X, y),
            "threshold": threshold,
            "train_oof": classification_metrics(y, scores, threshold),
            "genes": tuple(pipeline["budget"].selected_genes_) if name == "reduced" else None,
        }
    return ready


def choose_threshold(y, scores):
    precision, recall, thresholds = precision_recall_curve(y, scores)
    options = pd.DataFrame({
        "precision": precision[:-1], "recall": recall[:-1], "threshold": thresholds,
    })
    eligible = options.loc[options["recall"].ge(MIN_TRAIN_RECALL)]
    return float(eligible.sort_values(
        ["precision", "recall", "threshold"], ascending=False
    ).iloc[0]["threshold"])


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def classification_metrics(y, probabilities, threshold):
    tn, fp, fn, tp = confusion_matrix(y, probabilities >= threshold, labels=[0, 1]).ravel()
    return {
        "rappel": _ratio(tp, tp + fn),
        "precision": _ratio(tp, tp + fp),
        "f1": _ratio(2 * tp, 2 * tp + fp + fn),
        "specificite": _ratio(tn, tn + fp),
        "roc_auc": roc_auc_score(y, probabilities) if (tp + fn) and (tn + fp) else np.nan,
        "VN": tn, "FP": fp, "FN": fn, "VP": tp,
    }


def bootstrap_intervals(y, probabilities, thresholds, repeats=1000):
    """IC percentiles stratifiés, à seuil fixé, sur les mêmes tirages par modèle."""
    y = np.asarray(y)
    rng = np.random.default_rng(SEED)
    strata = [np.flatnonzero(y == label) for label in (0, 1)]
    samples = np.column_stack([
        rng.choice(indices, size=(repeats, len(indices)), replace=True) for indices in strata
    ])
    metrics = ["rappel", "precision", "f1", "specificite", "roc_auc"]
    by_model = {}
    intervals = {}
    for name, scores in probabilities.items():
        draws = pd.DataFrame([
            classification_metrics(y[index], scores[index], thresholds[name])
            for index in samples
        ])
        by_model[name] = draws
        intervals[name] = draws[metrics].quantile([0.025, 0.975]).T
    if {"full", "reduced"} <= by_model.keys():
        difference = by_model["reduced"][metrics] - by_model["full"][metrics]
        intervals["reduced - full"] = difference.quantile([0.025, 0.975]).T
    return pd.concat(intervals, names=["modèle", "métrique"]).set_axis(
        ["IC 2,5 %", "IC 97,5 %"], axis=1
    )


def subgroup_metrics(test, probabilities, thresholds):
    groups = {
        "Origine": test["Race"],
        "Sexe": test["Gender"].map({0: "Masculin", 1: "Féminin"}),
    }
    rows = []
    for variable, labels in groups.items():
        for group in sorted(labels.unique()):
            mask = labels.eq(group).to_numpy()
            y = test[TARGET].to_numpy()[mask]
            for name, scores in probabilities.items():
                metrics = classification_metrics(y, scores[mask], thresholds[name])
                rows.append({
                    "variable": variable, "groupe": group, "modèle": name,
                    "effectif": len(y), "GBM": y.sum(), **metrics,
                })
    return pd.DataFrame(rows).set_index(["variable", "groupe", "modèle"])
