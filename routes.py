"""Routes de l'API de supervision (Sujet 1).
Chaque route renvoie un triplet : (code HTTP, corps JSON, en-tetes supplementaires).
"""
import os
import re
from services import disk_info, manager, system_info, WorkerLimitError

# Cle d'administration : modifiable par la variable d'environnement ADMIN_TOKEN.
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "demo-local")


def error(status, code, message):
    """Format unique pour toutes les erreurs : {"error": ..., "message": ...}."""
    return status, {"error": code, "message": message}, {}


def authorized(headers):
    """Les actions qui modifient la machine exigent l'en-tete X-Admin-Key."""
    return headers.get("x-admin-key") == ADMIN_TOKEN


def dispatch(method, path, headers, body):
    # --- Sante de l'API ---------------------------------------------------
    if method == "GET" and path == "/health":
        return 200, {"status": "ok"}, {}

    # --- ETAPE 1 : informations systeme (lecture seule) -------------------
    if method == "GET" and path == "/api/system":
        return 200, system_info(), {}

    # --- ETAPE 2 : disque et liste des workers (lecture seule) ------------
    if method == "GET" and path == "/api/system/disk":
        return 200, disk_info(), {}

    if method == "GET" and path == "/api/workers":
        return 200, {"items": manager.list()}, {}

    # --- ETAPE 3 : demarrer un worker (protege par cle) -------------------
    if method == "POST" and path == "/api/workers":
        if not authorized(headers):
            return error(401, "unauthorized", "Cle invalide")
        if not isinstance(body, dict) or not isinstance(body.get("name"), str):
            return error(400, "invalid_body", "Champ name obligatoire")
        name = body["name"].strip()
        # Liste blanche : lettres, chiffres, tiret et underscore, 1 a 30 caracteres.
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", name):
            return error(400, "invalid_name", "Nom invalide")
        try:
            worker = manager.start(name)
        except WorkerLimitError:
            return error(409, "worker_limit", "Limite atteinte")
        return 201, worker, {"Location": f"/api/workers/{worker['id']}"}

    # --- ETAPE 4 : lire / arreter un worker par son identifiant -----------
    if path.startswith("/api/workers/"):
        identifier = path.removeprefix("/api/workers/")
        if not identifier or "/" in identifier:
            return error(404, "not_found", "Ressource introuvable")
        if method == "GET":
            worker = manager.get(identifier)
            if worker is None:
                return error(404, "not_found", "Worker introuvable")
            return 200, worker, {}
        if method == "DELETE":
            if not authorized(headers):
                return error(401, "unauthorized", "Cle invalide")
            if not manager.stop(identifier):
                return error(404, "not_found", "Worker introuvable")
            return 204, None, {}

    return error(404, "not_found", "Ressource introuvable")
