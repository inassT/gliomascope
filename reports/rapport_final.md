# GliomaScope

## Classification des gliomes sous contrainte de coût

Rapport final · Module Data Mining · Médecine, santé et bien-être

Décembre 2026

**Question étudiée**  
Quel compromis observe-t-on entre le coût relatif d’un panel de mutations et la capacité à identifier la classe GBM dans la cohorte UCI ?

| Jeu de test | Panel réduit | Rappel GBM du panel réduit |
| --- | --- | --- |
| 168 profils | IDH1, PTEN, ATRX | 65 sur 71 · 91,5 % |

Travail pédagogique sur une cohorte publique. Les classes sont celles du jeu de données UCI.

<!-- page -->

# Résumé et organisation

GliomaScope compare six familles de classifieurs pour distinguer les catégories LGG et GBM d’un extrait UCI issu de TCGA. Sur 839 lignes, un doublon exact a été retiré. Les 838 profils restants ont été répartis entre 670 profils d’entraînement et 168 profils de test. La sélection des modèles et des panels s’est faite sur dix plis stratifiés d’entraînement.

Le SVM retenu pour le modèle complet a ensuite été calibré. Le modèle réduit utilise trois indicateurs de mutation et les mêmes trois variables cliniques. Sur le test, il reconnaît 65 GBM sur 71, contre 63 pour le SVM complet, et produit trois faux positifs supplémentaires. Son coût estimé passe de 45 à 3 unités. La référence logistique conserve la meilleure ROC-AUC observée, à 0,921. L’incertitude sur les écarts, le caractère interne du test et l’hypothèse de coût encadrent l’interprétation.

| Partie | Pages |
| --- | --- |
| Problématique, données et exploration | 3–6 |
| Protocole, prétraitements et classifieurs | 7–9 |
| Sélection de panels et découverte de motifs | 10–11 |
| Évaluation, incertitude et explications | 12–14 |
| Application, conclusion et sources | 15–16 |

**Mots-clés** · Classification binaire, validation croisée, front de Pareto, Apriori, SHAP.

<!-- page -->

# 1. Problématique et objectifs

Une classification à partir de données cliniques et moléculaires peut servir à étudier la contribution de chaque type d’information. Dans GliomaScope, chaque variable de mutation représente le résultat binaire d’un test. Le projet étudie la possibilité de réduire le nombre de résultats nécessaires en conservant un rappel élevé sur la classe GBM.

| Objectif | Question | Indicateurs |
| --- | --- | --- |
| A · Classification | Quels modèles distinguent les deux classes ? | Rappel et précision GBM, F1, ROC-AUC, matrice de confusion. |
| B · Réduction de panel | Quel panel atteint un compromis coût-rappel favorable ? | Coût relatif, rappel GBM, front de Pareto. |
| C · Découverte de motifs | Quels profils et associations se dégagent dans l’entraînement ? | Silhouette, stabilité ARI, support, confiance, lift. |

Le rappel GBM mesure la part des GBM correctement reconnus. La précision indique la part de véritables GBM parmi les prédictions GBM, tandis que le F1 combine rappel et précision. La ROC-AUC mesure le classement des deux classes sur l’ensemble des seuils. Ces indicateurs éclairent des aspects complémentaires du compromis d’erreurs.

Dans cet exercice, le coût des variables cliniques vaut zéro. Les coûts moléculaires représentent un scénario ordinal de 1 à 3 unités par gène, défini par la fréquence observée de mutation. Les montants sont des hypothèses pédagogiques.

<!-- page -->

# 2. Données et contrôle de qualité

L’extrait public « Glioma Grading Clinical and Mutation Features » est distribué par UCI sous licence CC BY 4.0. Il est issu des projets TCGA-LGG et TCGA-GBM. La cible `Grade` code LGG par 0 et GBM par 1. L’âge est déjà exprimé en années décimales dans l’extrait local. [1]

| Élément | Contenu |
| --- | --- |
| Variables cliniques | Âge au diagnostic, sexe renseigné, catégorie d’origine. |
| Variables moléculaires | 20 indicateurs binaires. Le code 1 signifie muté. |
| Contrôles | 0 valeur manquante, 0 code binaire inattendu, 1 doublon exact. |
| Cohorte analysée | 838 profils distincts, dont 486 LGG et 352 GBM. |
| Partition stratifiée | Entraînement 389 LGG et 281 GBM. Test 97 LGG et 71 GBM. |

Le retrait du doublon précède la séparation afin qu’un profil identique ne se retrouve pas dans deux partitions. L’absence de valeurs manquantes explique l’absence d’une comparaison chiffrée entre suppression et imputation sur cet extrait. Le dictionnaire joint au dépôt donne la signification des 24 colonnes.

![Répartition des grades après retrait du doublon.](figures/eda_grades.png)

<!-- page -->

# 3. Exploration des variables cliniques

L’âge au diagnostic varie de 14,42 à 89,29 ans. La médiane passe de 41,66 ans dans le groupe LGG à 61,40 ans dans le groupe GBM. Les distributions se chevauchent, ce qui motive la combinaison de l’âge avec d’autres variables. La différence d’échelle entre l’âge et les indicateurs binaires justifie de tester des transformations pour les méthodes sensibles aux distances ou à la régularisation.

La catégorie `white` représente environ 91 % des observations. Une catégorie est représentée par un seul profil. Le protocole compare l’encodage one-hot, le regroupement des modalités rares et la suppression de cette variable. La répartition par origine motive également un tableau d’évaluation par sous-groupe.

![Distribution de l’âge au diagnostic par grade.](figures/eda_age.png)

L’analyse exploratoire a été réalisée avant la séparation et décrit l’ensemble de la cohorte. Le test final reste une évaluation interne. Les ajustements statistiques des pipelines et des seuils utilisent l’entraînement.

<!-- page -->

# 4. Exploration des mutations

Les 20 fréquences globales vont de 2,63 % à 48,09 %. IDH1 est muté chez environ 78,2 % des LGG et 6,5 % des GBM. Pour chaque gène, le test exact de Fisher compare les deux groupes à partir d’un tableau binaire. Les valeurs p sont corrigées par Benjamini–Hochberg sur les 20 comparaisons. Ces tests décrivent des associations dans la cohorte et servent à contextualiser les résultats.

La carte de co-mutations utilise le coefficient phi, équivalent à la corrélation de Pearson entre indicateurs binaires. Elle donne un aperçu des dépendances entre gènes qui peuvent conduire des sélections différentes à retenir une information en partie redondante.

![Fréquences de mutation par grade, sur les 838 profils distincts.](figures/eda_mutations.png)

<!-- page -->

# 5. Protocole expérimental

La séparation 80/20 utilise une graine de 42 et une stratification sur le grade. Les comparaisons supervisées emploient les mêmes dix plis stratifiés dans les 670 profils d’entraînement. Pour chaque pli, les transformations, le rééchantillonnage éventuel, la sélection de variables et l’estimateur sont ajustés sur la partie d’apprentissage du pli.

| Étape | Données d’ajustement | Résultat |
| --- | --- | --- |
| V1 | Plis d’entraînement | Références des six familles. |
| V2 | Plis d’entraînement | Réglages par grille et modèle complet. |
| V3 | Plis d’entraînement | Comparaison des panels par budget. |
| Calibration et seuil | Probabilités hors pli d’entraînement | Seuil propre à chaque SVM. |
| Évaluation | Partition finale de 168 profils | Métriques, matrices, intervalles et sous-groupes. |

Le classement des candidats privilégie le rappel GBM. Les égalités sont départagées par la ROC-AUC puis le F1. La V2 et la V3 emploient les mêmes plis pour sélectionner et comparer. Leurs scores servent donc à orienter le choix et peuvent être optimistes. Une validation croisée imbriquée apporterait une estimation plus rigoureuse de la procédure de réglage elle-même.

<!-- page -->

# 6. Comparaison des prétraitements

Les variantes ont été comparées avec un classifieur logistique commun. L’âge a été laissé brut, standardisé ou mis à l’échelle min-max. L’origine a été encodée par indicateurs, regroupée sous un seuil de fréquence de 2 % ou écartée. Le déséquilibre a été étudié via une pondération des classes et via SMOTENC. Cette variante de SMOTE traite le sexe, l’origine et les mutations comme catégoriels.

| Variante | Rappel | Précision | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| Référence | 0,907 | 0,814 | 0,857 | 0,922 |
| Âge min-max | 0,922 | 0,814 | 0,863 | 0,919 |
| Sans origine | 0,908 | 0,809 | 0,854 | 0,922 |
| Classes pondérées | 0,922 | 0,806 | 0,858 | 0,921 |
| Âge standardisé et SMOTENC | 0,922 | 0,812 | 0,861 | 0,917 |
| Chi² | 0,918 | 0,785 | 0,845 | 0,909 |
| Information mutuelle | 0,915 | 0,783 | 0,842 | 0,911 |
| RFE | 0,922 | 0,804 | 0,857 | 0,921 |

Les trois sélecteurs classiques conservent dix colonnes encodées. L’essai en unités de coût est distinct car il sélectionne les gènes en gardant les variables cliniques. Plusieurs variantes se situent à 0,922 de rappel moyen et l’écart-type du rappel est proche de 0,07 entre plis. Le min-max a été conservé comme option de recherche en V2. L’exclusion de l’origine donne une ROC-AUC proche de la référence sur ces plis, observation à approfondir sur une autre cohorte.

<!-- page -->

# 7. Modélisation supervisée

La V1 applique les réglages initiaux aux six familles. La V2 explore, selon la famille, la régularisation, le nombre de voisins, la profondeur, la taille minimale des feuilles et le nombre d’arbres. Elle compare aussi l’âge brut à l’échelle min-max, au sein du pipeline.

| Classifieur | Rappel V1 | ROC-AUC V1 | Rappel V2 | ROC-AUC V2 |
| --- | ---: | ---: | ---: | ---: |
| Régression logistique | 0,907 | 0,922 | 0,929 | 0,911 |
| KNN | 0,808 | 0,845 | 0,929 | 0,907 |
| Arbre de décision | 0,751 | 0,791 | 0,929 | 0,899 |
| Random Forest | 0,854 | 0,900 | 0,922 | 0,921 |
| SVM | 0,651 | 0,824 | 0,932 | 0,905 |
| XGBoost | 0,808 | 0,893 | 0,883 | 0,921 |

Le SVM a été choisi pour la suite avec une pénalisation C de 0,1 et une pondération équilibrée des classes. La régression logistique V1 constitue la référence de comparaison. Elle présente une ROC-AUC de 0,922 en validation croisée, supérieure à celle du SVM sélectionné. Le choix basé sur le rappel privilégie un point de fonctionnement, tandis que la ROC-AUC évalue la capacité de classement sur plusieurs seuils.

<!-- page -->

# 8. Panels et coût relatif

Chaque mutation coûte 1 unité à partir de 15 % de fréquence, 2 unités entre 5 % et 15 % et 3 unités sous 5 %. Dans chaque pli, une sélection gloutonne classe les gènes par information mutuelle divisée par le coût et ajoute les gènes compatibles avec le budget restant. Les coûts et les scores de sélection sont recalculés dans chaque partie d’ajustement.

Les budgets de 0 à 45 sont examinés par pas de 3. Sur le front de Pareto, le panel est choisi selon le plus faible coût moyen qui conserve au moins 95 % du rappel du SVM complet. Le budget de 3 a été retenu. Après réajustement sur tout l’entraînement, il comprend IDH1, PTEN et ATRX. Le coût passe de 45 à 3 unités, soit environ 93 % d’économie selon la grille principale.

![Front de Pareto. L’abscisse est le coût moyen réellement consommé dans les plis.](figures/modeling_pareto.png)

Une analyse de sensibilité recalcule les coûts du même panel sous d’autres seuils et sous coût uniforme. Elle mesure la dépendance à la grille pour un panel fixe. Une nouvelle sélection sous chaque grille constituerait une expérience complémentaire.

<!-- page -->

# 9. Découverte de motifs

K-Means utilise l’âge standardisé et les mutations. Le clustering hiérarchique utilise la distance de Jaccard entre profils binaires. Le nombre de groupes varie de deux à cinq. La stabilité est estimée par l’indice de Rand ajusté (ARI) sur les profils communs à cinq sous-échantillons. Les solutions retenues comptent deux groupes chacune, avec au moins dix profils par groupe.

| Méthode | Groupes | Silhouette | ARI moyen |
| --- | ---: | ---: | ---: |
| K-Means | 2 | 0,294 | 0,965 |
| Hiérarchique | 2 | 0,250 | 1,000 |

Les silhouettes modestes indiquent des groupes imparfaitement séparés, même avec un découpage stable sous rééchantillonnage. Les distances propres aux deux méthodes limitent la comparaison directe des silhouettes.

Apriori recherche des motifs d’au plus trois items avec un support minimal de 5 %. Avec une confiance minimale de 65 % et un lift supérieur à 1, 13 règles visent un grade et 8 relient des mutations. La règle PTEN et TP53 vers GBM a une confiance de 94,6 % et un lift de 2,26. La règle IDH1 et TP53 vers ATRX a une confiance de 73,1 % et un lift de 2,86. Ces règles décrivent des cooccurrences de l’entraînement.

![Projection ACP des groupes K-Means.](figures/modeling_clusters.png)

<!-- page -->

# 10. Test final et comparaison des versions

Les deux SVM sont calibrés par sigmoïde. Les seuils sont choisis sur des probabilités hors pli pour maximiser la précision parmi les seuils atteignant au moins 90 % de rappel GBM. Ils valent environ 0,645 pour le complet et 0,495 pour le réduit. La référence logistique conserve 0,500.

| Version | Rappel | Précision | F1 | ROC-AUC | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 · Logistique | 0,901 | 0,810 | 0,853 | 0,921 | 7 | 15 |
| V2 · SVM complet | 0,887 | 0,808 | 0,846 | 0,907 | 8 | 15 |
| V3 · SVM réduit | 0,915 | 0,783 | 0,844 | 0,904 | 6 | 18 |

Sur 71 GBM, la V3 retrouve 65 cas et la V2 en retrouve 63. Le panel réduit améliore le rappel observé de 2,8 points au prix de trois faux positifs supplémentaires. La V1 conserve le meilleur F1 et la meilleure ROC-AUC du test. Le SVM complet passe sous le rappel cible fixé sur l’entraînement, illustrant l’effet du changement de partition.

![Matrices de confusion. Lignes observées et colonnes prédites.](figures/evaluation_confusion.png)

<!-- page -->

# 11. Incertitude et sous-groupes

Les intervalles percentiles à 95 % sont issus de 1 000 rééchantillonnages stratifiés du test. Les tirages sont partagés entre modèles et les seuils sont conservés. Ces intervalles reflètent la variabilité de la partition finale conditionnellement aux modèles ajustés.

| Modèle | IC 95 % du rappel GBM | IC 95 % de la ROC-AUC |
| --- | --- | --- |
| V1 · Logistique | [0,817 à 0,958] | [0,874 à 0,957] |
| V2 · SVM complet | [0,803 à 0,958] | [0,853 à 0,949] |
| V3 · SVM réduit | [0,845 à 0,972] | [0,851 à 0,950] |

L’intervalle apparié du rappel réduit moins complet s’étend de 0,0 à 7,0 points à la précision affichée. L’intervalle de la différence de ROC-AUC va de −0,033 à 0,023. Une validation sur une cohorte indépendante permettrait d’estimer la stabilité de ces écarts.

Les résultats par sexe et par origine sont descriptifs et accompagnés des effectifs. La catégorie `american indian or alaska native` est absente du test. Pour un groupe sans exemple GBM, le rappel de cette classe est indéfini. Le regroupement des catégories rares n’est pas une preuve d’équité. Des effectifs appropriés et une évaluation indépendante sont nécessaires pour comparer les performances de groupe.

![Courbes ROC sur la partition finale.](figures/evaluation_roc.png)

<!-- page -->

# 12. Explicabilité des modèles

Les valeurs SHAP sont estimées sur la probabilité GBM des estimateurs calibrés, avec les variables d’entrée d’origine. Le fond de référence contient 20 profils d’entraînement. L’importance globale affichée agrège la valeur absolue des contributions sur 40 autres profils d’entraînement. La somme des contributions locales et de la valeur de base a été contrôlée numériquement.

![Contributions absolues moyennes pour les modèles complet et réduit.](figures/evaluation_shap_global.png)

Une contribution positive augmente la probabilité calculée relativement au fond de référence. La valeur dépend du modèle, du profil expliqué et du fond choisi. L’application reprend cette méthode à partir de deux profils synthétiques résumant l’entraînement. Les explications dans la démonstration utilisent donc une référence différente de celle du notebook.

<!-- page -->

# 13. Application et reproductibilité

La démonstration Streamlit charge les modèles calibrés et leurs seuils. Le formulaire affiche les 20 gènes du panel complet ou les trois du panel réduit. La confirmation que les statuts sont connus évite d’interpréter une mutation non renseignée comme absente. La prédiction affiche le grade proposé, la probabilité GBM et le seuil appliqué. Un bouton calcule les contributions SHAP à la demande.

| Ressource | Contenu |
| --- | --- |
| `01_eda.ipynb` | Qualité, distributions, tests exploratoires, coûts. |
| `02_preprocessing.ipynb` | Partition et comparaisons par plis. |
| `03_modeling.ipynb` | Classifieurs, grilles, budgets, clustering, Apriori. |
| `04_evaluation.ipynb` | Calibration, test final, bootstrap, sous-groupes et SHAP. |
| `app/streamlit_app.py` | Interface de démonstration. |

La reproductibilité repose sur la version locale du CSV UCI, la graine 42, l’environnement Python 3.11 et les dépendances du dépôt. Le lancement local se fait avec `python -m streamlit run app/streamlit_app.py`. L’interface est identifiée comme démonstration pédagogique. Les deux parcours de prédiction, la saisie et les contributions ont été vérifiés localement. Les temps observés dans les tests d’interface couvrent des cas de démonstration.

<!-- page -->

# Conclusion et sources

Le projet montre qu’un panel de trois mutations peut constituer un compromis sur cette cohorte. Sur les 168 profils réservés, il obtient un rappel GBM de 91,5 % et une ROC-AUC de 0,904 pour un coût hypothétique de 3 unités. Le SVM complet atteint 88,7 % de rappel et 0,907 de ROC-AUC pour 45 unités. La référence logistique atteint la ROC-AUC la plus élevée, à 0,921. La sélection dépend donc de l’importance donnée au rappel, aux faux positifs et au coût relatif.

La petite taille de l’échantillon, la répartition inégale entre groupes, l’exploration initiale de la cohorte entière et la nature hypothétique des coûts limitent la portée des résultats. Une validation externe, une mesure séparée de la calibration et une analyse de robustesse de la sélection à plusieurs grilles permettraient de consolider la conclusion. Le fonctionnement présenté est pédagogique.

## Références et ressources

[1] Tasci, E., Camphausen, K., Krauze, A. et Zhuge, Y. (2022). *Glioma Grading Clinical and Mutation Features Dataset*. UCI Machine Learning Repository. CC BY 4.0. DOI 10.24432/C5R62J.

https://doi.org/10.24432/C5R62J

Sources des résultats, figures et paramètres dans le dépôt. Les quatre notebooks, le dictionnaire des données et le README documentent la démarche et les commandes de reproduction.
