INVESTING IN SHORT-TERM RENTALS IN LISBON
=========================================

Data-driven study of the Lisbon short-term rental market (Airbnb), built from
the Inside Airbnb open data (snapshot of 19 September 2026, licence CC BY 4.0).
The goal is to help an investor decide where to invest and which product to
offer. The notebooks, report and slides are written in French.

Data source: https://insideairbnb.com/get-the-data/


PROJECT STRUCTURE
-----------------

Pré-traitement/            Part A - Data cleaning and pre-processing
  Part_A.ipynb / .pdf        Scope and data governance, initial exploration,
                             type harmonisation, imputation, duplicates and
                             outliers, post-cleaning quality checks.
                             Produces clean_listing.csv, clean_reviews.csv,
                             listings_propre.parquet and reviews_propre.parquet.

Analyse du marché/         Part B - The market
  Part_B.ipynb / .pdf        Feature engineering, joins, and answers to
                             four questions: market size and dynamics,
                             competition (individuals vs professionals), where
                             to invest, and the legal framework.
                        

Prise de décision/         Part C - The winning product
  Part_C.ipynb / .pdf        Amenity price premiums at similar capacity,
                             price / occupancy trade-off, profile of the most
                             profitable listings, choice of property and costs.

Analyse des commentaires/  Part D - Review analysis (NLP)
  Part_D.ipynb / .pdf        Language detection and choice of the English
                             corpus, word clouds, n-grams, specificities per
                             neighbourhood, lexical score.

streamlit/                 Part E - Interactive dashboard
  app.py                     Streamlit app with filters on neighbourhood,
                             housing type, capacity and multi-listing hosts.
  E_Streamlit.ipynb          Notebook that launches the app on Google Colab.
  requirements.txt           Minimal dependencies to run the app only.
  Streamlit.mp4              Video demo of the app.

Note de décision.pdf       Final decision note.
Diapo.pptx                 Presentation slides.
requirements.txt           Python dependencies for the whole project.


PIPELINE
--------

  Inside Airbnb (listings.csv.gz, reviews.csv.gz) + neighbourhoods.csv
        |
        v   Part A
  clean_listing.csv / clean_reviews.csv, listings_propre.parquet, reviews_propre.parquet
        |
        v   Part B
  listings_marche.parquet, quartiers_marche.parquet, avis_par_mois.parquet
        |
        +--> Part C (reads the Part B outputs)
        |
        +--> Part D (reads the Part A outputs)

        |
        +--> Part E (Streamlit app reads the Part B outputs)




RUNNING THE NOTEBOOKS
---------------------

The notebooks were developed on Google Colab and read/write their files on a
Google Drive folder ("Espace de partage DM"). To run them:

  - Either keep using Google Colab with the same Drive layout, or
  - Run them locally and adapt the paths at the top of each notebook, and
    remove the `google.colab` / `drive.mount` cells.

The raw Inside Airbnb files and the cleaned tables are NOT included in this
repository. Download listings.csv.gz, reviews.csv.gz and neighbourhoods.csv
for Lisbon from Inside Airbnb, then run the parts in order: A, B, C and D
(C and D only need the outputs of A and B respectively).


IMPORTANT NOTES
---------------

  - Occupancy and revenue figures are estimates derived from reviews and the
    listed price (Inside Airbnb method), not actual bookings.
  - Amenity premiums measure associations, not causal effects.
  - The legal information in the app is indicative. Always check the zoning
    and registration requirements for the exact address of a property.


DATA LICENCE
------------

Data from Inside Airbnb, licensed under CC BY 4.0.
Population data: INE (Portugal), Census 2021.
