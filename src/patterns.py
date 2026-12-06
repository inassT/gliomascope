from itertools import combinations

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config import SEED, TARGET
from src.data import GENES


def compare_clusters(train):
    age = StandardScaler().fit_transform(train[["Age_at_diagnosis"]])
    mutations = train.loc[:, list(GENES)]
    numeric = np.column_stack((age, mutations))
    binary = mutations.to_numpy(dtype=bool)
    methods = {
        "K-Means": (numeric, "euclidean", lambda k: KMeans(k, n_init=20, random_state=SEED)),
        "Hiérarchique": (binary, "jaccard", lambda k: AgglomerativeClustering(
            n_clusters=k, metric="jaccard", linkage="average"
        )),
    }
    rng = np.random.default_rng(SEED)
    subsamples = [np.sort(rng.choice(len(train), int(0.8 * len(train)), replace=False)) for _ in range(5)]
    rows = []
    profiles = {}
    for name, (features, metric, estimator) in methods.items():
        for k in range(2, 6):
            labels = estimator(k).fit_predict(features)
            samples = [pd.Series(estimator(k).fit_predict(features[index]), index=index)
                       for index in subsamples]
            agreement = []
            for left, right in combinations(samples, 2):
                common = left.index.intersection(right.index)
                agreement.append(adjusted_rand_score(left.loc[common], right.loc[common]))
            rows.append({
                "méthode": name, "k": k,
                "silhouette": silhouette_score(features, labels, metric=metric),
                "stabilité_ARI": np.mean(agreement),
                "effectif_min": np.bincount(labels).min(),
            })
            profiles[name, k] = labels
    return pd.DataFrame(rows), profiles, numeric


def mutation_rules(train, min_support=0.05, min_confidence=0.65):
    labels = {0: "Grade=LGG", 1: "Grade=GBM"}
    transactions = train.loc[:, list(GENES)].astype(bool).copy()
    for grade, label in labels.items():
        transactions[label] = train[TARGET].eq(grade)
    itemsets = apriori(transactions, min_support=min_support, use_colnames=True, max_len=3)
    rules = association_rules(itemsets, metric="confidence", min_threshold=min_confidence)
    grades = set(labels.values())
    mutation_antecedent = rules["antecedents"].map(grades.isdisjoint)
    one_consequence = rules["consequents"].map(len).eq(1)
    rules = rules.loc[mutation_antecedent & one_consequence & rules["lift"].gt(1),
                      ["antecedents", "consequents", "support", "confidence", "lift"]].copy()
    for column in ("antecedents", "consequents"):
        rules[column] = rules[column].map(lambda items: ", ".join(sorted(items)))
    return rules.sort_values(["lift", "support", "antecedents"], ascending=[False, False, True])
