# GliomaScope

Projet pédagogique de data mining sur les classes LGG et GBM. L’étude compare la performance de classification et le coût relatif des panels de mutations. [Jeu de données de Tasci et al. (2022), UCI, CC BY 4.0](https://doi.org/10.24432/C5R62J).

## Résultats sur la partition de test

| Modèle | Rappel GBM | Précision GBM | ROC-AUC | Coût relatif |
| --- | ---: | ---: | ---: | ---: |
| Régression logistique | 90,1 % | 81,0 % | 0,921 | 45 |
| SVM complet | 88,7 % | 80,8 % | 0,907 | 45 |
| SVM réduit | 91,5 % | 78,3 % | 0,904 | 3 |

Le panel réduit utilise IDH1, PTEN et ATRX. Il retrouve 65 des 71 GBM sur les
168 profils du test interne. Les coûts sont des unités hypothétiques.
Le [rapport final PDF](reports/Rapport_final_GliomaScope.pdf) présente les
intervalles d’incertitude, les limites et les expériences de reproduction.

![Front de Pareto estimé sur les plis d’entraînement](reports/figures/modeling_pareto.png)

## Reproduire l’analyse exploratoire

Avec Python 3.11 et l’environnement virtuel activé, exécuter depuis la racine du dépôt.

```powershell
python -m pip install -r requirements.txt
python -c "from src.data import download_raw; download_raw()"
python -m ipykernel install --user --name gliomascope --display-name "GliomaScope (.venv)"
python -m jupyter notebook notebooks/01_eda.ipynb
```

La commande de téléchargement est nécessaire si le CSV local est absent. Sélectionner le noyau **GliomaScope (.venv)** et exécuter toutes les cellules. Les figures sont exportées dans `reports/figures/`.

- [Notebook exploratoire](notebooks/01_eda.ipynb)
- [Comparaison des prétraitements](notebooks/02_preprocessing.ipynb)
- [Modélisation, coût et motifs](notebooks/03_modeling.ipynb)
- [Évaluation finale et SHAP](notebooks/04_evaluation.ipynb)
- [Dictionnaire de données](reports/dictionnaire_donnees.md)
- [Introduction et constats](reports/rapport.md)

Le notebook 02 utilise le même CSV et le même noyau. Il reconstruit la partition
stratifiée de façon déterministe et compare les pipelines sur les seuls plis
d’entraînement. Les 168 profils du test sont réservés à l’évaluation finale.

Le notebook 03 compare les six classifieurs, règle les modèles en validation
croisée et génère le front de Pareto. Il produit aussi les profils de clusters,
les règles Apriori et le fichier `models/candidats.joblib` à utiliser pour
l’évaluation finale. Exécuter le notebook avec le même noyau.

Le notebook 04 charge ces candidats, fixe les seuils sur l’entraînement,
puis évalue les modèles sur la partition réservée. Il exporte les graphiques
d’évaluation et le fichier `models/evaluation.joblib` pour la démonstration.

## Lancer la démonstration Streamlit

Depuis la racine du dépôt, avec l’environnement virtuel activé et les
dépendances installées.

```powershell
python -m streamlit run app/streamlit_app.py
```

L’application charge `models/evaluation.joblib` et `models/demo_background.json`.
Le CSV UCI est nécessaire pour régénérer ces fichiers. Pour recréer les modèles,
exécuter les notebooks 03 puis 04. Pour recréer la référence SHAP, exécuter
`python -m src.demo_background`.

Sélectionner le panel complet ou réduit, remplir les données cliniques et
indiquer les gènes mutés parmi ceux dont le statut est connu. La prédiction
affiche la probabilité GBM et le seuil fixé lors de l’évaluation. L’explication
SHAP est calculée à la demande, par rapport à deux profils synthétiques
résumant l’entraînement.

## Soutenance

Le [diaporama](reports/Soutenance_GliomaScope.pptx) contient des notes
chronométrées pour un oral de 15 minutes, dont 2 min 35 de démonstration.
La [vidéo de secours](reports/Demo_secours_GliomaScope.mp4) montre le
parcours Streamlit avec un profil fictif et des légendes en français.
