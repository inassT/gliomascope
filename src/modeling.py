import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, cross_validate
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import MinMaxScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.config import SEED, TARGET
from src.costs import mutation_costs
from src.preprocessing import BudgetSelector, evaluate_pipeline, make_pipeline, validation_folds


METRICS = ("recall", "precision", "f1", "roc_auc")
MIN_RECALL_RETENTION = 0.95


def model_candidates():
    return {
        "Logistique": (LogisticRegression(max_iter=2000), {
            "C": [0.1, 1, 10], "class_weight": [None, "balanced"],
        }),
        "KNN": (KNeighborsClassifier(), {
            "n_neighbors": [5, 11, 21], "weights": ["uniform", "distance"],
        }),
        "Arbre": (DecisionTreeClassifier(random_state=SEED), {
            "max_depth": [3, 6, None], "min_samples_leaf": [3, 10],
        }),
        "Random Forest": (RandomForestClassifier(random_state=SEED, n_jobs=1), {
            "max_depth": [5, None], "min_samples_leaf": [1, 5],
        }),
        "SVM": (SVC(), {
            "C": [0.1, 1, 10], "class_weight": [None, "balanced"],
        }),
        "XGBoost": (XGBClassifier(random_state=SEED, n_jobs=1, eval_metric="logloss"), {
            "max_depth": [2, 4], "n_estimators": [50, 100],
        }),
    }


def rank_results(results):
    return pd.DataFrame.from_dict(results, orient="index").sort_values(
        ["recall", "roc_auc", "f1"], ascending=False, kind="stable"
    )


def summarize_scores(scores):
    return {
        **{metric: scores[f"test_{metric}"].mean() for metric in METRICS},
        "recall_std": scores["test_recall"].std(ddof=1),
    }


def compare_classifiers(train):
    baseline = {}
    tuned = {}
    searches = {}
    X, y = train.drop(columns=TARGET), train[TARGET]
    for name, (estimator, params) in model_candidates().items():
        baseline[name] = summarize_scores(evaluate_pipeline(train, make_pipeline(estimator=estimator)))
        pipeline = make_pipeline(estimator=estimator)
        grid = {f"model__{param}": values for param, values in params.items()}
        grid["prepare__age"] = ["passthrough", MinMaxScaler()]
        search = GridSearchCV(
            pipeline, grid, scoring=METRICS, refit=False, cv=validation_folds(),
            error_score="raise",
        ).fit(X, y)
        runs = pd.DataFrame(search.cv_results_)
        chosen = runs.sort_values(
            ["mean_test_recall", "mean_test_roc_auc", "mean_test_f1"],
            ascending=False, kind="stable",
        ).iloc[0]
        tuned[name] = {metric: chosen[f"mean_test_{metric}"] for metric in METRICS}
        tuned[name]["recall_std"] = pd.Series(
            [chosen[f"split{fold}_test_recall"] for fold in range(search.n_splits_)]
        ).std()
        searches[name] = chosen["params"]
    ranking = rank_results(tuned)
    winner = ranking.index[0]
    estimator = model_candidates()[winner][0]
    best = make_pipeline(estimator=estimator).set_params(**searches[winner])
    return rank_results(baseline), ranking, searches, best


def compare_panels(train, full_pipeline, budgets=range(0, 46, 3)):
    X, y = train.drop(columns=TARGET), train[TARGET]
    folds = list(validation_folds().split(X, y))
    # Les hyperparamètres et la mise à l'échelle sont communs aux panels.
    pipelines = {"Complet": clone(full_pipeline)}
    for budget in budgets:
        pipelines[f"Budget {budget}"] = clone(full_pipeline).set_params(
            budget=BudgetSelector(budget)
        )

    rows = {}
    fitted = {}
    full_cost = mutation_costs(X)["cout_relatif"].sum()
    fold_full_costs = [mutation_costs(X.iloc[fit])["cout_relatif"].sum() for fit, _ in folds]
    for name, pipeline in pipelines.items():
        scores = cross_validate(
            pipeline, X, y, cv=folds, scoring=METRICS, return_estimator=True, error_score="raise"
        )
        fitted[name] = pipeline.fit(X, y)
        if name == "Complet":
            cost = full_cost
            fold_costs = fold_full_costs
        else:
            cost = pipeline["budget"].panel_cost_
            fold_costs = [model["budget"].panel_cost_ for model in scores["estimator"]]
        rows[name] = {
            **summarize_scores(scores),
            "cout_cv": pd.Series(fold_costs).mean(), "cout_entrainement": cost,
        }

    results = pd.DataFrame.from_dict(rows, orient="index")
    best_recall_at_cost = results.groupby("cout_cv")["recall"].transform("max")
    frontier = results[results["recall"].eq(best_recall_at_cost)].sort_values("cout_cv")
    frontier = frontier[frontier["recall"].gt(frontier["recall"].cummax().shift(fill_value=-1))]
    threshold = MIN_RECALL_RETENTION * results.loc["Complet", "recall"]
    eligible = frontier[
        (frontier["recall"] >= threshold)
        & (frontier["cout_entrainement"] < full_cost)
    ]
    selected = eligible.index[0] if not eligible.empty else None
    return results, frontier, selected, fitted
