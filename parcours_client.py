"""Parcours HTTP identique sous Windows, macOS et Linux (Python standard uniquement).
Exécuter APRÈS avoir démarré server.py dans un autre terminal.
"""
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:" + os.environ.get("PORT", "8080")
TOKEN = "demo-local"  # Cle reservee a cette demonstration locale.


def request(method, path, body=None, token=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        headers["X-Admin-Key"] = TOKEN
    req = Request(BASE + path, data=data, headers=headers, method=method)
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as exc:
        response = exc  # Les codes 4xx sont des reponses HTTP, pas une panne du test.
    with response:
        raw = response.read()
        return response.status, json.loads(raw.decode("utf-8")) if raw else None


def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: attendu {expected}, obtenu {actual}")
    print(f"OK  {label}: HTTP {actual}")


def main():
    check("Sante de l'API", request("GET", "/health")[0], 200)
    check("Infos systeme", request("GET", "/api/system")[0], 200)
    check("Espace disque", request("GET", "/api/system/disk")[0], 200)
    check("Liste des workers", request("GET", "/api/workers")[0], 200)
    check("Acces refuse sans cle", request("POST", "/api/workers", {"name": "demo"})[0], 401)
    identifier = None
    try:
        status, worker = request("POST", "/api/workers", {"name": "parcours"}, token=True)
        check("Creation d'un processus", status, 201)
        identifier = worker["id"]
        print("    PID reel de la machine :", worker["pid"])
        check("Lecture du processus", request("GET", "/api/workers/" + identifier)[0], 200)
        check("Nom refuse", request("POST", "/api/workers", {"name": ".."}, token=True)[0], 400)
        check("Acces a une ressource absente", request("GET", "/api/workers/inconnu")[0], 404)
    finally:
        if identifier:
            check("Arret du processus", request("DELETE", "/api/workers/" + identifier, token=True)[0], 204)
            check("Processus supprime", request("GET", "/api/workers/" + identifier)[0], 404)
    print("PARCOURS TERMINE - Tous les controles sont valides.")


if __name__ == "__main__":
    try:
        main()
    except (URLError, ConnectionError):
        sys.exit("Connexion impossible : demarrer server.py avant ce parcours.")
    except (AssertionError, KeyError, TypeError) as error:
        sys.exit(f"Verification echouee : {error}")
