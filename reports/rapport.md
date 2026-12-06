# GliomaScope

## Introduction

GliomaScope étudie si quelques données cliniques et un panel réduit de mutations suffisent à distinguer les classes LGG et GBM telles qu’elles sont définies dans le jeu de données. Le projet relève du module de data mining et utilise un extrait public des cohortes TCGA-LGG et TCGA-GBM distribué par UCI. L’extrait chargé contient 839 observations, trois variables cliniques et vingt indicateurs de mutation. [Tasci et al. (2022), jeu de données UCI, CC BY 4.0](https://doi.org/10.24432/C5R62J).

Le premier objectif est de comparer des classifieurs en privilégiant le rappel sur la classe GBM. Le deuxième est de mesurer le compromis entre le rappel et le nombre de tests, pondérés par des coûts relatifs. Le troisième est d’explorer des profils de patients et des associations entre mutations. Les comparaisons supervisées suivront une validation croisée stratifiée à dix plis sur l’entraînement et une évaluation finale sur une partition de 20 % de la cohorte.

Les coûts représentent un scénario de travail, exprimé en unités relatives à partir de la fréquence des mutations. Le panel complet vaut 45 unités dans le scénario exploratoire. L’exploration a porté sur toute la cohorte et les résultats du futur test constitueront une validation interne. GliomaScope est un projet pédagogique sans validation clinique.

## Constats et décisions

| Constat | Impact | Décision |
| --- | --- | --- |
| Aucune valeur manquante et aucun code binaire inattendu dans le CSV local. | L’imputation et la suppression de valeurs manquantes donneraient le même jeu sur cet extrait. | Documenter la qualité observée. |
| Un doublon exact sur 839 lignes. | Une même combinaison de variables et de cible pourrait apparaître dans plusieurs partitions. | Utiliser les 838 profils distincts pour l’EDA et dédoublonner avant la partition. |
| Après dédoublonnage, 486 LGG et 352 GBM. | Le déséquilibre des grades est modéré. | Stratifier la partition et comparer la référence, la pondération des classes et le suréchantillonnage dans les plis. |
| Âges compris entre 14,42 et 89,29 ans. Médianes de 41,66 ans pour LGG et de 61,40 ans pour GBM. | L’âge est déjà numérique et présente une échelle différente des indicateurs binaires. | Comparer différentes mises à l’échelle dans les pipelines. |
| IDH1 est muté chez 78,2 % des LGG et 6,5 % des GBM. | La fréquence de mutation varie selon le grade sur cette cohorte. | Réaliser la sélection de variables sur l’entraînement et appliquer une correction de Benjamini–Hochberg aux tests exploratoires de Fisher. |
| La modalité `white` représente environ 91 % des observations. Une modalité ne compte qu’un profil. | Les estimations par sous-groupe seront fragiles pour les petits effectifs. | Comparer le one-hot, le regroupement appris dans les plis et l’exclusion de l’origine. Indiquer les effectifs avec les résultats par groupe. |
| Les fréquences de mutation s’étendent de 2,63 % à 48,09 %. | Le choix des seuils de coût peut modifier le classement des panels. | Fixer les seuils à 5 % et 15 % pour le premier scénario, recalculer les fréquences à partir de l’entraînement et tester la sensibilité aux coûts. |

![Fréquences de mutation par grade](figures/eda_mutations.png)

## Comparaison des prétraitements

La partition stratifiée contient 670 profils pour l’entraînement et 168 pour
l’évaluation finale. Les résultats ci-dessous sont des moyennes sur dix plis
d’entraînement, avec la régression logistique comme classifieur commun.

| Variante | Rappel GBM | F1 GBM | ROC-AUC |
| --- | ---: | ---: | ---: |
| Référence | 0,907 | 0,857 | 0,922 |
| Âge min-max | 0,922 | 0,863 | 0,919 |
| Sans origine | 0,908 | 0,854 | 0,922 |
| Âge standardisé et SMOTENC | 0,922 | 0,861 | 0,917 |
| Sélection sous budget de 12 unités | 0,922 | 0,843 | 0,908 |

Plusieurs variantes atteignent un rappel moyen de 0,922 à trois décimales.
L’écart-type du rappel entre les plis se situe autour de 0,07 pour la plupart
d’entre elles. Le panel sous budget atteint ce même rappel moyen avec une
précision GBM de 0,780, contre 0,814 pour la référence. Le choix final du
prétraitement et du panel dépendra des comparaisons de la phase de modélisation.
Le [notebook 02](../notebooks/02_preprocessing.ipynb) contient toutes les variantes.

## Modélisation et compromis coût-performance

Les six familles de classifieurs ont été comparées sur les dix mêmes plis
d’entraînement. La V2 règle les hyperparamètres et compare l’âge brut à la
mise à l’échelle min-max. Le SVM est retenu selon le rappel GBM.

| Itération | Modèle | Rappel GBM | Précision GBM | F1 GBM | ROC-AUC | Coût du panel ajusté |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| V1 | Régression logistique | 0,907 | 0,814 | 0,857 | 0,922 | 45 |
| V2 | SVM complet | 0,932 | 0,768 | 0,841 | 0,905 | 45 |
| V3 | SVM réduit | 0,936 | 0,749 | 0,831 | 0,892 | 3 |

Le panel réduit réajusté sur l’entraînement comprend IDH1, PTEN et ATRX.
Son coût relatif passe de 45 à 3 unités, soit une réduction d’environ 93 %.
La règle de sélection conserve au moins 95 % du rappel du modèle complet
parmi les budgets étudiés. La baisse de précision et de ROC-AUC devra être
examinée lors du test final. Les estimations du tableau participent à la
sélection des modèles et peuvent être optimistes.

![Front de Pareto du coût relatif et du rappel GBM](figures/modeling_pareto.png)

## Clusters et associations

Parmi les solutions dont chaque groupe contient au moins dix profils, les
deux méthodes retiennent deux groupes. K-Means atteint une silhouette de
0,294 et un ARI moyen de 0,965 sur les sous-échantillons. Le clustering
hiérarchique atteint une silhouette de 0,250 et un ARI moyen de 1,000.
Les silhouettes utilisent les distances propres aux deux méthodes.

Apriori trouve 13 règles vers un grade et 8 entre mutations avec un support
d’au moins 5 %, une confiance d’au moins 65 % et un lift supérieur à 1.
Par exemple, la règle PTEN et TP53 vers GBM a un support de 5,2 %,
une confiance de 94,6 % et un lift de 2,26. Le [notebook de modélisation](../notebooks/03_modeling.ipynb)
contient les profils de groupes et les détails des règles.

## Évaluation finale sur les 168 profils réservés

Les SVM ont été calibrés par sigmoïde. Pour chacun, le seuil a été fixé sur
les prédictions hors pli d’entraînement en maximisant la précision parmi
les seuils qui atteignaient au moins 90 % de rappel GBM. La référence
logistique conserve un seuil de 0,5.

| Modèle | Rappel GBM | IC à 95 % du rappel | Précision GBM | F1 GBM | ROC-AUC | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 · Logistique | 0,901 | [0,817 ; 0,958] | 0,810 | 0,853 | 0,921 | 7 | 15 |
| V2 · SVM complet | 0,887 | [0,803 ; 0,958] | 0,808 | 0,846 | 0,907 | 8 | 15 |
| V3 · SVM réduit | 0,915 | [0,845 ; 0,972] | 0,783 | 0,844 | 0,904 | 6 | 18 |

Le panel réduit retrouve deux GBM supplémentaires par rapport au SVM complet
sur les 71 GBM du test, avec trois faux positifs supplémentaires. Le gain
de rappel observé est de 2,8 points, avec un intervalle bootstrap apparié
allant de 0 à 7,0 points. La référence logistique conserve les meilleures
valeurs observées de F1 et de ROC-AUC.

Les comparaisons par origine et sexe sont descriptives. La modalité
`american indian or alaska native` est absente du test. Les résultats
restent propres à cette partition interne de la cohorte UCI.
Le [notebook d’évaluation](../notebooks/04_evaluation.ipynb) détaille
les sous-groupes, les scénarios de coûts et les contributions SHAP.

![Courbes ROC de l’évaluation finale](figures/evaluation_roc.png)

## Application de démonstration

L’interface Streamlit réutilise les modèles calibrés et leurs seuils figés.
Elle adapte la saisie aux 20 gènes du panel complet ou aux 3 gènes du panel
réduit. La prédiction requiert les trois variables cliniques et une
confirmation que le statut de chaque gène du panel est connu.
L’explication SHAP locale est calculée à la demande à partir de deux profils
synthétiques, construits à partir des modes des variables et de l’âge médian
par grade dans l’entraînement. Le [README](../README.md#lancer-la-démonstration-streamlit)
donne la commande de lancement.
