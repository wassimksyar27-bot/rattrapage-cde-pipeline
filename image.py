"""
Génère le notebook analyse.ipynb avec nbformat.
Le notebook est ensuite exécuté avec nbclient pour produire des sorties réelles.
"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

# ----------------------------------------------------------------------------
md = """\
# Analyse des utilisateurs — Mini Pipeline de Données

**Module :** Collecte et Exploration des Données — Rattrapage
**Auteur :** Wassim

Ce notebook se connecte à la base de données PostgreSQL alimentée par `pipeline.py`
(table `utilisateurs`) et réalise :

1. Des requêtes SQL d'exploration des données.
2. Un graphique en barres des extensions d'adresses e-mail.
3. Une carte interactive des utilisateurs à partir des coordonnées géographiques de l'API.
"""
cells.append(nbf.v4.new_markdown_cell(md))

# ----------------------------------------------------------------------------
code_imports = """\
import re
import warnings
import requests
import pandas as pd
import psycopg2
import matplotlib.pyplot as plt
import folium

warnings.filterwarnings("ignore")  # masque le warning pandas/psycopg2 (sans impact sur les résultats)

# Configuration de connexion à la base de données (identique à pipeline.py)
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "rattrapage_cde",
    "user": "postgres",
    "password": "postgres",
}

API_URL = "https://jsonplaceholder.typicode.com/users"
"""
cells.append(nbf.v4.new_code_cell(code_imports))

# ----------------------------------------------------------------------------
cells.append(nbf.v4.new_markdown_cell("## 1. Connexion à la base de données"))

code_conn = """\
conn = psycopg2.connect(**DB_CONFIG)
print("Connexion à la base 'rattrapage_cde' établie avec succès ✅")
"""
cells.append(nbf.v4.new_code_cell(code_conn))

# ----------------------------------------------------------------------------
cells.append(nbf.v4.new_markdown_cell("## 2. Requêtes SQL"))
cells.append(nbf.v4.new_markdown_cell("### 2.1 Nombre total d'utilisateurs enregistrés"))

code_q1 = """\
query_total = "SELECT COUNT(*) AS total_utilisateurs FROM utilisateurs;"
df_total = pd.read_sql(query_total, conn)
df_total
"""
cells.append(nbf.v4.new_code_cell(code_q1))

cells.append(nbf.v4.new_markdown_cell("### 2.2 Utilisateurs dont l'e-mail se termine par `.net`"))

code_q2 = """\
query_net = "SELECT id, nom, email, ville FROM utilisateurs WHERE email LIKE '%%.net' ORDER BY id;"
df_net = pd.read_sql(query_net, conn)
df_net
"""
cells.append(nbf.v4.new_code_cell(code_q2))

cells.append(nbf.v4.new_markdown_cell("### 2.3 Utilisateurs dont l'e-mail se termine par `.biz`"))

code_q3 = """\
query_biz = "SELECT id, nom, email, ville FROM utilisateurs WHERE email LIKE '%%.biz' ORDER BY id;"
df_biz = pd.read_sql(query_biz, conn)
df_biz
"""
cells.append(nbf.v4.new_code_cell(code_q3))

# ----------------------------------------------------------------------------
cells.append(nbf.v4.new_markdown_cell("## 3. Visualisations"))
cells.append(nbf.v4.new_markdown_cell(
    "### 3.1 Graphique des extensions d'adresses e-mail\n\n"
    "On extrait l'extension de chaque adresse e-mail stockée dans la table "
    "`utilisateurs`, puis on compte le nombre d'utilisateurs par extension."
))

code_chart = """\
query_all_emails = "SELECT email FROM utilisateurs;"
df_emails = pd.read_sql(query_all_emails, conn)

# Extraction de l'extension (tout ce qui suit le dernier point)
df_emails["extension"] = df_emails["email"].apply(lambda e: "." + e.split(".")[-1].lower())

extension_counts = df_emails["extension"].value_counts().sort_index()
print(extension_counts)

plt.figure(figsize=(8, 5))
bars = plt.bar(extension_counts.index, extension_counts.values, color="#4C72B0", edgecolor="black")
plt.title("Nombre d'utilisateurs par extension d'adresse e-mail", fontsize=13, fontweight="bold")
plt.xlabel("Extension de l'e-mail")
plt.ylabel("Nombre d'utilisateurs")
plt.xticks(rotation=0)

for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, height + 0.05, int(height),
              ha="center", va="bottom", fontsize=10)

plt.tight_layout()
plt.savefig("extensions_email.png", dpi=150)
plt.show()
"""
cells.append(nbf.v4.new_code_cell(code_chart))

# ----------------------------------------------------------------------------
cells.append(nbf.v4.new_markdown_cell(
    "### 3.2 Carte interactive des utilisateurs\n\n"
    "La table `utilisateurs` ne contient pas les coordonnées géographiques "
    "(non demandées dans le schéma de la table). On les récupère donc à nouveau "
    "depuis l'API JSONPlaceholder (`address.geo`) et on les associe aux "
    "utilisateurs présents dans la base via leur `id`, afin de construire la carte."
))

code_map = """\
# Récupération des coordonnées géographiques depuis l'API (non stockées en base)
response = requests.get(API_URL, timeout=10)
api_users = response.json()
geo_by_id = {
    u["id"]: (float(u["address"]["geo"]["lat"]), float(u["address"]["geo"]["lng"]))
    for u in api_users
}

# Utilisateurs présents dans la base
query_users = "SELECT id, nom, ville FROM utilisateurs ORDER BY id;"
df_users = pd.read_sql(query_users, conn)

# Création de la carte centrée sur la moyenne des coordonnées
carte = folium.Map(location=[0, 0], zoom_start=2, tiles="CartoDB positron")

for _, row in df_users.iterrows():
    lat, lng = geo_by_id[row["id"]]
    folium.Marker(
        location=[lat, lng],
        popup=f"<b>{row['nom']}</b><br>Ville : {row['ville']}",
        tooltip=row["nom"],
        icon=folium.Icon(color="blue", icon="user", prefix="fa"),
    ).add_to(carte)

carte.save("carte_utilisateurs.html")
carte
"""
cells.append(nbf.v4.new_code_cell(code_map))

# ----------------------------------------------------------------------------
cells.append(nbf.v4.new_markdown_cell("## 4. Fermeture de la connexion"))
code_close = """\
conn.close()
print("Connexion fermée.")
"""
cells.append(nbf.v4.new_code_cell(code_close))

nb["cells"] = cells

with open("/home/claude/mini_pipeline/analyse.ipynb", "w") as f:
    nbf.write(nb, f)

print("Notebook généré avec succès.")