"""
pipeline.py
------------
Mini pipeline de données - Module Collecte et Exploration des Données

Ce script :
1. Récupère les données des 10 utilisateurs depuis l'API JSONPlaceholder
   (https://jsonplaceholder.typicode.com/users)
2. Se connecte à une base de données PostgreSQL
3. Crée (si nécessaire) la table `utilisateurs`
4. Insère/Met à jour les données extraites dans cette table

Auteur : Wassim
Module : Collecte et Exploration des Données - Rattrapage
"""

import sys
import logging
import requests
import psycopg2
from psycopg2 import sql

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
API_URL = "https://jsonplaceholder.typicode.com/users"

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "rattrapage_cde",
    "user": "postgres",
    "password": "1937",
}

TABLE_NAME = "utilisateurs"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------------
# Étape 1 : Extraction des données depuis l'API
# ----------------------------------------------------------------------------
def fetch_users(api_url: str = API_URL) -> list[dict]:
    """Récupère la liste des utilisateurs depuis l'API JSONPlaceholder.

    Returns:
        list[dict]: liste brute des utilisateurs renvoyés par l'API.
    """
    logger.info("Récupération des données depuis %s ...", api_url)
    response = requests.get(api_url, timeout=10)
    response.raise_for_status()
    users = response.json()
    logger.info("%d utilisateurs récupérés depuis l'API.", len(users))
    return users


def transform_users(raw_users: list[dict]) -> list[tuple]:
    """Transforme les données brutes de l'API au format attendu par la table SQL.

    Champs conservés : id, nom (name), email, ville (address.city)

    Returns:
        list[tuple]: liste de tuples (id, nom, email, ville)
    """
    rows = []
    for user in raw_users:
        rows.append(
            (
                user["id"],
                user["name"],
                user["email"],
                user["address"]["city"],
            )
        )
    logger.info("%d lignes prêtes pour l'insertion.", len(rows))
    return rows


# ----------------------------------------------------------------------------
# Étape 2 : Connexion et insertion dans PostgreSQL
# ----------------------------------------------------------------------------
def get_connection():
    """Ouvre une connexion à la base de données PostgreSQL."""
    logger.info("Connexion à la base de données '%s' ...", DB_CONFIG["dbname"])
    conn = psycopg2.connect(**DB_CONFIG)
    return conn


def create_table(conn) -> None:
    """Crée la table `utilisateurs` si elle n'existe pas déjà."""
    create_query = sql.SQL(
        """
        CREATE TABLE IF NOT EXISTS {table} (
            id     INTEGER PRIMARY KEY,
            nom    VARCHAR(255) NOT NULL,
            email  VARCHAR(255) NOT NULL,
            ville  VARCHAR(255) NOT NULL
        );
        """
    ).format(table=sql.Identifier(TABLE_NAME))

    with conn.cursor() as cur:
        cur.execute(create_query)
    conn.commit()
    logger.info("Table '%s' vérifiée / créée avec succès.", TABLE_NAME)


def insert_users(conn, rows: list[tuple]) -> None:
    """Insère les utilisateurs dans la table.

    Utilise ON CONFLICT pour permettre de relancer le script plusieurs fois
    sans créer de doublons (upsert sur la clé primaire `id`).
    """
    insert_query = sql.SQL(
        """
        INSERT INTO {table} (id, nom, email, ville)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (id) DO UPDATE
            SET nom   = EXCLUDED.nom,
                email = EXCLUDED.email,
                ville = EXCLUDED.ville;
        """
    ).format(table=sql.Identifier(TABLE_NAME))

    with conn.cursor() as cur:
        cur.executemany(insert_query, rows)
    conn.commit()
    logger.info("%d utilisateurs insérés/mis à jour dans la table '%s'.", len(rows), TABLE_NAME)


# ----------------------------------------------------------------------------
# Point d'entrée principal
# ----------------------------------------------------------------------------
def main() -> None:
    try:
        raw_users = fetch_users()
        rows = transform_users(raw_users)
    except requests.RequestException as exc:
        logger.error("Erreur lors de la récupération des données API : %s", exc)
        sys.exit(1)

    try:
        conn = get_connection()
    except psycopg2.OperationalError as exc:
        logger.error("Erreur de connexion à la base de données : %s", exc)
        sys.exit(1)

    try:
        create_table(conn)
        insert_users(conn, rows)
    finally:
        conn.close()
        logger.info("Connexion à la base de données fermée.")

    logger.info("Pipeline terminé avec succès ✅")


if __name__ == "__main__":
    main()
