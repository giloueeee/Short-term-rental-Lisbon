# Investing in Short-Term Rentals in Lisbon

![Faut-il investir à Lisbonne ? Location courte durée : marché, réglementation, produit et avis voyageurs.](Couverture.jpg)
<p align="center">
  <img src="Image/Couverture.jpg" width="200" />
</p>
Data-driven study of the Lisbon short-term rental market (Airbnb), built from the [Inside Airbnb](https://insideairbnb.com/get-the-data/) open data (snapshot of 19 September 2026, licence CC BY 4.0). The goal is to help an investor decide where to invest and which product to offer.

> The notebooks, report and slides are written in French.

## Project structure

| Path | Part | Content |
|------|------|---------|
| `Pré-traitement/` (`Part_A.ipynb`) | **A. Pre-processing** | Data cleaning: scope and data governance, initial exploration, type harmonisation, imputation, duplicates and outliers, post-cleaning quality checks. |
| `Analyse du marché/` (`Part_B.ipynb`) | **B. The market** | Feature engineering, joins, and answers to four questions: market size and dynamics, competition (individuals vs professionals), where to invest, and the legal framework. |
| `Prise de décision/` (`Part_C.ipynb`) | **C. The winning product** | Amenity price premiums at similar capacity, price / occupancy trade-off, profile of the most profitable listings, choice of property and costs. |
| `Analyse des commentaires/` (`Part_D.ipynb`) | **D. Review analysis** | Language detection and choice of the English corpus, word clouds, n-grams, specificities per neighbourhood, lexical score. |
| `streamlit/` | **E. Interactive dashboard** | `app.py`: Streamlit app with filters on neighbourhood, housing type, capacity and multi-listing hosts. |
| `Note de décision.pdf` | | Final decision note. |
| `Diapo.pptx` | | Presentation slides. |
| `requirements.txt` | | Python dependencies for the whole project. |

## Pipeline

```text
Inside Airbnb (listings.csv.gz, reviews.csv.gz) + neighbourhoods.csv
        │
        ▼  Part A
clean_listing.csv / clean_reviews.csv, listings_propre.parquet, reviews_propre.parquet
        │
        ├──▶ Part D  (reads the Part A outputs)
        │
        ▼  Part B
listings_marche.parquet, quartiers_marche.parquet, avis_par_mois.parquet
        │
        ├──▶ Part C  (reads the Part B outputs)
        │
        └──▶ Part E  (Streamlit app reads the Part B outputs)
```

## Running the notebooks

The raw Inside Airbnb files and the cleaned tables are **not** included in this repository. Download `listings.csv.gz`, `reviews.csv.gz` and `neighbourhoods.csv` for Lisbon from Inside Airbnb, then run the parts in order: A, B, C and D.

## Important notes

- Occupancy and revenue figures are estimates derived from reviews and the listed price (Inside Airbnb method), not actual bookings.
- Amenity premiums measure associations, not causal effects.
- The legal information in the app is indicative. Always check the zoning and registration requirements for the exact address of a property.

## Data licence

- Data from Inside Airbnb, licensed under CC BY 4.0.
- Population data: INE (Portugal), Census 2021.
