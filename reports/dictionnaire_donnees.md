# Dictionnaire des données

Le fichier local `data/raw/glioma_raw.csv` contient 23 variables explicatives et une cible. L’âge est déjà exprimé en années décimales dans l’extrait UCI chargé. Les modalités de `Race` ci-dessous reprennent les valeurs du CSV. [Tasci et al. (2022), jeu de données UCI, CC BY 4.0](https://doi.org/10.24432/C5R62J).

| Colonne | Type | Interprétation ou modalités |
| --- | --- | --- |
| `Gender` | Catégorielle binaire | Sexe renseigné, 0 = masculin, 1 = féminin. |
| `Age_at_diagnosis` | Numérique continue | Âge au diagnostic en années. |
| `Race` | Catégorielle nominale | `white`, `black or african american`, `asian`, `american indian or alaska native`. |
| `IDH1` | Binaire | Statut de mutation du gène IDH1. |
| `TP53` | Binaire | Statut de mutation du gène TP53. |
| `ATRX` | Binaire | Statut de mutation du gène ATRX. |
| `PTEN` | Binaire | Statut de mutation du gène PTEN. |
| `EGFR` | Binaire | Statut de mutation du gène EGFR. |
| `CIC` | Binaire | Statut de mutation du gène CIC. |
| `MUC16` | Binaire | Statut de mutation du gène MUC16. |
| `PIK3CA` | Binaire | Statut de mutation du gène PIK3CA. |
| `NF1` | Binaire | Statut de mutation du gène NF1. |
| `PIK3R1` | Binaire | Statut de mutation du gène PIK3R1. |
| `FUBP1` | Binaire | Statut de mutation du gène FUBP1. |
| `RB1` | Binaire | Statut de mutation du gène RB1. |
| `NOTCH1` | Binaire | Statut de mutation du gène NOTCH1. |
| `BCOR` | Binaire | Statut de mutation du gène BCOR. |
| `CSMD3` | Binaire | Statut de mutation du gène CSMD3. |
| `SMARCA4` | Binaire | Statut de mutation du gène SMARCA4. |
| `GRIN2A` | Binaire | Statut de mutation du gène GRIN2A. |
| `IDH2` | Binaire | Statut de mutation du gène IDH2. |
| `FAT4` | Binaire | Statut de mutation du gène FAT4. |
| `PDGFRA` | Binaire | Statut de mutation du gène PDGFRA. |
| `Grade` | Cible binaire | 0 = LGG (gliome de grade inférieur), 1 = GBM (glioblastome). |

Pour les 20 gènes, 0 signifie « non muté » et 1 « muté » selon le codage UCI.
