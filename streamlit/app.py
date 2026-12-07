"""Exploration du marché lisboète à partir des exports nettoyés de A et B."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

SNAPSHOT = pd.Timestamp("2026-09-19")
QUARTIER = "freguesia"
REVENU = "estimated_revenue_l365d"
OCCUPATION = "estimated_occupancy_l365d"
TYPE = "room_type"
TYPES = {
    "Entire home/apt": "Logement entier",
    "Private room": "Chambre privée",
    "Shared room": "Chambre partagée",
    "Hotel room": "Chambre d’hôtel",
}
EQUIPEMENTS = {
    "eq_parking": "Parking",
    "eq_climatisation": "Climatisation",
    "eq_lave_vaisselle": "Lave-vaisselle",
    "eq_arrivee_autonome": "Arrivée autonome",
    "eq_balcon_terrasse": "Balcon ou terrasse",
    "eq_espace_travail": "Espace de travail",
    "eq_ascenseur": "Ascenseur",
    "eq_lave_linge": "Lave-linge",
    "eq_vue": "Vue",
    "eq_piscine": "Piscine",
}
ZONES = {
    "Hors contention": "#087f72",
    "Contention relative": "#ac6500",
    "Contention absolue": "#a33c50",
}


def chemin_table(nom):
    racine = Path(__file__).resolve().parent
    for dossier in (racine, racine / "clean", racine / "project_sources"):
        direct = dossier / nom
        if direct.is_file():
            return direct
        copies = sorted(dossier.glob(f"[0-9][0-9]-{nom}"))
        if len(copies) == 1:
            return copies[0]
    raise FileNotFoundError(nom)


@st.cache_data(show_spinner=False)
def lire_table(chemin, modification, colonnes=None):
    return pd.read_parquet(chemin, columns=colonnes)


def table(nom, colonnes=None):
    chemin = chemin_table(nom)
    return lire_table(chemin, chemin.stat().st_mtime_ns, colonnes)


def nombre(valeur, decimales=0):
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


def part(valeur):
    return "—" if pd.isna(valeur) else f"{nombre(100 * valeur, 1)} %"


def graphique(fig, cle):
    fig.update_layout(
        margin=dict(l=12, r=16, t=16, b=16),
        legend_title_text="",
        hoverlabel=dict(namelength=-1),
    )
    st.plotly_chart(fig, width="stretch", key=cle, config={"displaylogo": False})


def marche(selection, actifs, comparables):
    st.header("Le marché")
    ligne = st.columns(4)
    ligne[0].metric("Source", "Inside Airbnb")
    ligne[1].metric("Date du snapshot", "19 sept. 2026")
    ligne[2].metric("Annonces filtrées", nombre(len(selection)))
    ligne[3].metric("Annonces actives", nombre(len(actifs)), part(len(actifs) / len(selection)),
                    delta_color="off")
    st.caption("Une annonce active a un avis sur les 12 derniers mois, un prix publié et un calendrier ouvert.")
    ligne = st.columns(2)
    ligne[0].metric("Avec un avis sur 12 mois", nombre(selection["active_large"].sum()))
    ligne[1].metric("Avis sur 6 mois et prix publié", nombre(selection["active_recente"].sum()))

    st.subheader("Saisonnalité des avis")
    try:
        avis = table("reviews_propre.parquet", ["listing_id", "date"])
    except FileNotFoundError:
        st.info("Ajoutez reviews_propre.parquet pour afficher les avis mensuels filtrés.")
    else:
        fin = SNAPSHOT.to_period("M")
        mois = pd.period_range(fin - 12, fin - 1, freq="M")
        dates = pd.to_datetime(avis.loc[avis["listing_id"].isin(selection["id"]), "date"])
        mensuel = dates.dt.to_period("M").value_counts().reindex(mois, fill_value=0)
        graphique(px.line(x=mois.to_timestamp(), y=mensuel.to_numpy(), markers=True,
                         labels={"x": "Mois", "y": "Nombre d’avis"}), "avis")
        st.caption("Douze mois calendaires complets avant le snapshot. Les avis servent d’indicateur de l’activité.")

    st.subheader("Concentration de la concurrence")
    if comparables.empty:
        st.info("Aucune annonce active avec un prix exploitable dans cette sélection.")
        return
    multi = comparables["hote_multi_annonces"]
    revenus = comparables.groupby("host_id")[REVENU].sum().sort_values()
    total = revenus.sum()
    top = int(np.ceil(0.1 * len(revenus)))
    ligne = st.columns(4)
    ligne[0].metric("Annonces des multi-annonceurs", part(multi.mean()))
    ligne[1].metric("Revenu des multi-annonceurs",
                    part(comparables.loc[multi, REVENU].sum() / total if total else np.nan))
    ligne[2].metric("Revenu du top 10 % des hôtes", part(revenus.tail(top).sum() / total if total else np.nan))
    if total > 0:
        x = np.linspace(0, 1, len(revenus) + 1)
        y = np.r_[0, revenus.cumsum().to_numpy() / total]
        gini = 1 - np.sum((y[:-1] + y[1:]) * np.diff(x))
        ligne[3].metric("Indice de Gini", nombre(gini, 2))
        fig = go.Figure()
        fig.add_scatter(x=x, y=y, name="Répartition observée", mode="lines")
        fig.add_scatter(x=[0, 1], y=[0, 1], name="Égalité parfaite", mode="lines", line_dash="dash")
        fig.update_xaxes(title="Part cumulée des hôtes", tickformat=".0%")
        fig.update_yaxes(title="Part cumulée du revenu estimé", tickformat=".0%")
        graphique(fig, "lorenz")
    st.caption("Périmètre actif hors prix extrêmes. Un hôte multi-annonces gère au moins deux annonces dans le snapshot.")


def investir(selection, actifs, comparables, quartiers):
    st.header("Où investir")
    st.subheader("Comparer les freguesias")
    synthese = quartiers.set_index(QUARTIER)[["population_2021", "zone_contention"]].copy()
    synthese = synthese.loc[synthese.index.isin(selection[QUARTIER])]
    synthese["Annonces actives"] = actifs.groupby(QUARTIER).size().reindex(synthese.index, fill_value=0)
    synthese["Actives pour 1 000 habitants"] = 1000 * synthese["Annonces actives"] / synthese["population_2021"]
    synthese = synthese.join(comparables.groupby(QUARTIER).agg(**{
        "Prix médian (€/nuit)": ("price", "median"),
        "Occupation médiane (nuits/an)": (OCCUPATION, "median"),
        "Revenu médian estimé (€/an)": (REVENU, "median"),
        "Annonces comparables": ("id", "size"),
    }))
    synthese["Annonces comparables"] = synthese["Annonces comparables"].fillna(0).astype(int)
    label_revenu = "Revenu médian estimé (€/an)"
    if synthese[label_revenu].notna().any():
        graphique(px.scatter(
            synthese.dropna(subset=[label_revenu]).reset_index(),
            x="Actives pour 1 000 habitants", y=label_revenu, size="Annonces comparables",
            color="zone_contention", color_discrete_map=ZONES, hover_name=QUARTIER,
            hover_data=["Prix médian (€/nuit)", "Occupation médiane (nuits/an)"],
        ), "quartiers")
    st.dataframe(synthese.drop(columns="population_2021").rename(columns={"zone_contention": "Zone (partie B)"})
                 .sort_values(label_revenu, ascending=False).round(1), width="stretch")
    st.caption("Densité des annonces actives filtrées rapportée à la population INE 2021. Médianes des actives hors prix extrêmes.")

    par_type = comparables.groupby([QUARTIER, "Type de logement"]).agg(**{
        "Annonces comparables": ("id", "size"),
        "Prix médian (€/nuit)": ("price", "median"),
        "Occupation médiane (nuits/an)": (OCCUPATION, "median"),
        label_revenu: (REVENU, "median"),
    })
    with st.expander("Détail par quartier et type de logement"):
        st.dataframe(par_type.round(1), width="stretch")

    with st.expander("Classement des quartiers pour un logement entier"):
        entiers = comparables.loc[comparables["logement_entier"]]
        classement = entiers.groupby(QUARTIER).agg(
            annonces=("id", "size"), revenu=(REVENU, "median"), occupation=(OCCUPATION, "median")
        ).join(synthese[["Actives pour 1 000 habitants", "zone_contention"]])
        classement = classement.loc[classement["annonces"].ge(30)].copy()
        if classement.empty:
            st.info("Aucun quartier ne compte au moins 30 logements entiers comparables dans la sélection.")
        else:
            classement["Rang moyen"] = pd.concat([
                classement["revenu"].rank(ascending=False),
                classement["occupation"].rank(ascending=False),
                classement["Actives pour 1 000 habitants"].rank(),
            ], axis=1).mean(axis=1)
            st.dataframe(classement.sort_values("Rang moyen").rename(columns={
                "annonces": "Logements entiers comparables", "revenu": label_revenu,
                "occupation": "Occupation médiane (nuits/an)", "zone_contention": "Zone (partie B)",
            }).round(1), width="stretch")
            st.caption("Le rang moyen donne le même poids au revenu, à l’occupation et à la faible densité de concurrence.")

    st.subheader("Enregistrement et zones de contention")
    st.markdown(
        "L’exploitation en **Alojamento Local (AL)** exige un enregistrement et une assurance "
        "de responsabilité civile. En zone de contention absolue ou relative, les nouveaux "
        "enregistrements relèvent des exceptions prévues par le règlement municipal. "
        "Vérifiez le zonage à l’adresse du bien. Pour un projet de moyenne durée, vérifiez "
        "les conditions du bail envisagé."
        "\n\n[Guide officiel de l’AL](https://www.gov.pt/guias/alojamento-local) · "
        "[Assurance AL](https://www.gov.pt/servicos/enviar-comprovativo-de-seguro-do-alojamento-local) · "
        "[Règlement municipal et carte en annexe IV]"
        "(https://www.lisboa.pt/fileadmin/info_administrativa/normativas/regulamentos/comercio/Regulamento_Municipal_Alojamento_Local_Alteracao_2025.pdf)"
    )
    vide = selection["license_format"].eq("Vide").mean()
    colonnes = st.columns(2)
    colonnes[0].metric("Champ licence renseigné", part(1 - vide))
    colonnes[1].metric("Champ licence vide", part(vide))
    duree = np.where(selection["minimum_nights"].ge(30), "30 nuits ou plus", "Moins de 30 nuits")
    licences = selection.assign(**{"Séjour minimum": duree}).groupby(
        ["Séjour minimum", "statut_licence"]
    ).size().rename("Annonces").reset_index()
    licences["Part du groupe"] = licences["Annonces"] / licences.groupby("Séjour minimum")["Annonces"].transform("sum")
    fig = px.bar(licences, x="Séjour minimum", y="Part du groupe", color="statut_licence",
                 hover_data=["Annonces"])
    fig.update_yaxes(tickformat=".0%")
    graphique(fig, "licences")
    st.caption("Le champ de licence est déclaratif. Un champ vide est un signal à vérifier au registre AL.")
    with st.expander("Formats déclarés et détail par type de logement"):
        st.dataframe(pd.crosstab(selection["license_format"], selection["Type de logement"]), width="stretch")


def primes_equipements(produit):
    capacite = pd.cut(produit["accommodates"], bins=[0, 2, 4, 6, np.inf])
    lignes = []
    for colonne, nom in EQUIPEMENTS.items():
        for mesure, libelle in [("price", "Prix par nuit"), (REVENU, "Revenu annuel estimé")]:
            stats = produit.groupby([capacite, colonne], observed=True)[mesure].agg(["median", "count"])
            medianes = stats["median"].unstack().reindex(columns=[False, True])
            effectifs = stats["count"].unstack().reindex(columns=[False, True]).fillna(0)
            valides = effectifs.ge(10).all(axis=1) & medianes[False].gt(0)
            if valides.any():
                ecarts = medianes.loc[valides, True] / medianes.loc[valides, False] - 1
                poids = effectifs.loc[valides].sum(axis=1)
                lignes.append({
                    "Équipement": nom, "Indicateur": libelle, "Prime": np.average(ecarts, weights=poids),
                    "Annonces comparées": int(poids.sum()), "Classes retenues": int(valides.sum()),
                })
    return pd.DataFrame(lignes)


def produit_gagnant(comparables):
    st.header("Quel produit")
    produit = comparables.loc[comparables["logement_entier"] & comparables["accommodates"].gt(0)]
    st.caption(f"Périmètre de la partie C · {nombre(len(produit))} logements entiers actifs, hors prix extrêmes.")
    if produit.empty:
        st.info("Sélectionnez des logements entiers pour explorer les équipements et l’arbitrage tarifaire.")
        return
    st.subheader("Prime des équipements à capacité similaire")
    primes = primes_equipements(produit)
    if primes.empty:
        st.info("Échantillon insuffisant pour mesurer une prime à capacité similaire.")
    else:
        fig = px.bar(primes.sort_values("Prime"), x="Prime", y="Équipement", color="Indicateur",
                     orientation="h", barmode="group", hover_data=["Annonces comparées", "Classes retenues"])
        fig.update_xaxes(title="Écart de médiane avec et sans l’équipement", tickformat=".0%")
        graphique(fig, "equipements")
    st.caption("Moyenne pondérée par effectif dans les classes 1–2, 3–4, 5–6 et 7+ voyageurs. "
               "Chaque classe retenue compte au moins 10 annonces de chaque côté. Les primes mesurent des associations.")

    st.subheader("Arbitrage entre tarif et occupation")
    base = produit.dropna(subset=[OCCUPATION, REVENU]).copy()
    if base["prix_par_personne"].nunique() < 2:
        st.info("Il faut au moins deux tarifs distincts pour comparer des tranches de prix.")
        return
    base["Tranche"] = 1 + pd.qcut(base["prix_par_personne"], q=min(10, len(base)), labels=False, duplicates="drop")
    tranches = base.groupby("Tranche").agg(**{
        "Tarif min.": ("prix_par_personne", "min"),
        "Tarif max.": ("prix_par_personne", "max"),
        "Tarif médian (€/personne/nuit)": ("prix_par_personne", "median"),
        "Occupation médiane (nuits/an)": (OCCUPATION, "median"),
        "Revenu médian estimé (€/an)": (REVENU, "median"),
        "Annonces": ("id", "size"),
    }).reset_index()
    tarif = "Tarif médian (€/personne/nuit)"
    for cle, indicateur in [("occupation", "Occupation médiane (nuits/an)"),
                            ("revenu", "Revenu médian estimé (€/an)")]:
        fig = px.line(tranches, x=tarif, y=indicateur, markers=True,
                      hover_data=["Tranche", "Annonces", "Tarif min.", "Tarif max."])
        graphique(fig, cle)
    meilleur = tranches.loc[tranches["Revenu médian estimé (€/an)"].idxmax()]
    st.markdown(f"Revenu médian maximal dans la sélection **{nombre(meilleur['Revenu médian estimé (€/an)'])} €/an** "
                f"pour la tranche de **{nombre(meilleur['Tarif min.'], 2)} à "
                f"{nombre(meilleur['Tarif max.'], 2)} €/personne/nuit**.")
    st.caption(f"Jusqu’à dix tranches d’effectifs proches, recalculées après filtrage. "
               f"{part(base[OCCUPATION].eq(255).mean())} des annonces atteignent le plafond d’estimation de 255 nuits.")


def main():
    st.set_page_config(page_title="Airbnb à Lisbonne", layout="wide")
    st.title("Investir dans la location courte durée à Lisbonne")
    st.caption("[Inside Airbnb](https://insideairbnb.com/get-the-data/) · Snapshot du 19 septembre 2026 · CC BY 4.0")
    try:
        annonces = table("listings_marche.parquet")
        quartiers = table("quartiers_marche.parquet")
    except FileNotFoundError as erreur:
        st.error(f"Table nettoyée manquante · {erreur}. Placez-la dans le dossier du script ou dans clean/.")
        st.stop()

    annonces["Type de logement"] = annonces[TYPE].map(TYPES).fillna(annonces[TYPE])
    with st.sidebar:
        st.header("Filtres")
        zones = st.multiselect("Quartier", sorted(annonces[QUARTIER].dropna().unique()), placeholder="Tous les quartiers")
        types = st.multiselect("Type de logement", sorted(annonces["Type de logement"].dropna().unique()),
                               placeholder="Tous les types")
        capacite_max = int(annonces["accommodates"].max())
        bas, haut = st.slider("Capacité (voyageurs)", min_value=1, max_value=max(2, capacite_max),
                              value=(1, max(2, capacite_max)))
        multi = st.checkbox("Hôtes multi-annonces uniquement")
        st.caption("Une sélection vide pour le quartier ou le type inclut toutes les valeurs.")

    selection = annonces
    if zones:
        selection = selection.loc[selection[QUARTIER].isin(zones)]
    if types:
        selection = selection.loc[selection["Type de logement"].isin(types)]
    if (bas, haut) != (1, max(2, capacite_max)):
        selection = selection.loc[selection["accommodates"].between(bas, haut)]
    if multi:
        selection = selection.loc[selection["hote_multi_annonces"]]

    st.caption(f"{nombre(len(selection))} annonces dans la sélection sur {nombre(len(annonces))} à Lisbonne.")
    if selection.empty:
        st.warning("Aucune annonce ne correspond aux filtres actuels.")
        st.stop()
    actifs = selection.loc[selection["annonce_active"]]
    comparables = actifs.loc[~actifs["prix_extreme"] & actifs["price"].gt(0)]
    marche_tab, investir_tab, produit_tab = st.tabs(["Le marché", "Où investir", "Quel produit"])
    with marche_tab:
        marche(selection, actifs, comparables)
    with investir_tab:
        investir(selection, actifs, comparables, quartiers)
    with produit_tab:
        produit_gagnant(comparables)
    st.caption("L’occupation et le revenu brut sont des estimations fondées sur les avis et le prix affiché. "
               "[Méthode Inside Airbnb](https://insideairbnb.com/data-assumptions/)")


if __name__ == "__main__":
    main()
