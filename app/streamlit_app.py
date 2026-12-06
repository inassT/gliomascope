from pathlib import Path
import sys

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import MODELS
from src.data import GENES


ORIGINS = {
    "white": "Blanche",
    "black or african american": "Noire ou afro-américaine",
    "asian": "Asiatique",
    "american indian or alaska native": "Autochtone d’Amérique ou d’Alaska",
}
SEX = {0: "Masculin", 1: "Féminin"}
PANELS = {"reduced": "Panel réduit", "full": "Panel complet"}


@st.cache_resource
def load_models():
    return joblib.load(MODELS / "evaluation.joblib")


@st.cache_data
def load_background():
    return pd.read_json(MODELS / "demo_background.json")


def explain(candidate, inputs):
    from src.explain import explain_probabilities

    values = explain_probabilities(candidate, load_background(), inputs)[0]
    contributions = pd.Series(values.values, index=values.feature_names)
    names = {"Gender": "Sexe", "Age_at_diagnosis": "Âge", "Race": "Origine"}
    return float(values.base_values), contributions.rename(index=names)


def render_result(candidate, result):
    probability = result["probability"]
    threshold = candidate["threshold"]
    grade = "GBM" if probability >= threshold else "LGG"
    st.subheader("Résultat")
    grade_column, score_column, threshold_column = st.columns(3)
    grade_column.metric("Grade prédit", grade)
    score_column.metric("Probabilité estimée de GBM", f"{probability:.1%}")
    threshold_column.metric("Seuil GBM du modèle", f"{threshold:.1%}")

    if "explanation" not in result and st.button("Afficher l’explication SHAP"):
        try:
            with st.spinner("Calcul des contributions SHAP…"):
                result["explanation"] = explain(candidate, result["inputs"])
        except FileNotFoundError:
            st.error("Le fichier de référence SHAP est absent. Générez-le selon le README.")

    if "explanation" in result:
        base, contributions = result["explanation"]
        st.subheader("Contributions à la prédiction")
        st.caption(
            f"Probabilité de référence : {base:.1%}. "
            "Le calcul utilise deux profils synthétiques résumant l’entraînement. "
            "Une contribution positive augmente la probabilité estimée de GBM."
        )
        ordered = contributions.reindex(contributions.abs().sort_values(ascending=False).index)
        chart = (100 * ordered).rename("Contribution (points de pourcentage)").to_frame()
        st.bar_chart(chart, horizontal=True, sort=False)
        with st.expander("Valeurs des contributions"):
            st.dataframe(chart.style.format("{:+.2f}"))


def main():
    st.set_page_config(page_title="GliomaScope", layout="centered")
    st.title("GliomaScope")
    st.warning("Démonstration pédagogique. Cet outil ne constitue pas un dispositif de diagnostic.")

    try:
        models = load_models()
    except FileNotFoundError:
        st.error("Les modèles évalués sont absents. Exécutez le notebook 04 selon le README.")
        st.stop()

    options = [name for name in PANELS if name in models]
    panel = st.radio(
        "Modèle", options, format_func=PANELS.__getitem__, horizontal=True,
        on_change=lambda: st.session_state.pop("result", None),
    )
    candidate = models[panel]
    genes = candidate["genes"] or GENES
    st.caption(f"{len(genes)} statuts de mutation requis · {' · '.join(genes)}")

    with st.form(f"inputs_{panel}"):
        age = st.number_input("Âge au diagnostic (années)", min_value=0.0, max_value=120.0,
                              value=None, step=1.0)
        sex = st.selectbox("Sexe renseigné", SEX, index=None, format_func=SEX.__getitem__)
        origin = st.selectbox("Origine renseignée", ORIGINS, index=None, format_func=ORIGINS.__getitem__)
        mutated = st.multiselect("Gènes mutés", genes, help="Sélectionnez les mutations détectées.")
        verified = st.checkbox("Je connais le statut de tous les gènes du panel")
        submitted = st.form_submit_button("Prédire le grade", type="primary")

    if submitted:
        st.session_state.pop("result", None)
        if age is None or sex is None or origin is None or not verified:
            st.error("Renseignez les trois données cliniques et confirmez les statuts de mutation.")
        else:
            inputs = pd.DataFrame([{
                "Age_at_diagnosis": age, "Gender": sex, "Race": origin,
                **{gene: int(gene in mutated) for gene in genes},
            }])
            probability = float(candidate["estimator"].predict_proba(inputs)[0, 1])
            st.session_state["result"] = {"inputs": inputs, "probability": probability}

    if "result" in st.session_state:
        render_result(candidate, st.session_state["result"])


if __name__ == "__main__":
    main()
