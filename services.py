"""Acces au systeme autorise pour le cours : lecture + processus crees par cette API."""
from __future__ import annotations

import atexit
import os
import platform
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_WORKER = _ROOT / "demo_worker.py"


def system_info():
    """Informations reelles mais limitees a des donnees de demonstration."""
    return {"os": platform.system(), "osVersion": platform.release(),
            "logicalCpuCount": os.cpu_count()}


def disk_info():
    """Espace du disque qui contient le projet, en octets."""
    usage = shutil.disk_usage(_ROOT)
    return {"totalBytes": usage.total, "usedBytes": usage.used, "freeBytes": usage.free}


class WorkerLimitError(Exception):
    pass


class WorkerManager:
    """L'API peut arreter uniquement les processus qu'elle a elle-meme demarres."""
    def __init__(self):
        self._workers = {}
        self._lock = threading.RLock()
        atexit.register(self.cleanup)

    def _view(self, identifier, row):
        process = row["process"]
        return {"id": identifier, "name": row["name"], "pid": process.pid,
                "status": "running" if process.poll() is None else "stopped"}

    def list(self):
        with self._lock:
            return [self._view(i, w) for i, w in self._workers.items()]

    def get(self, identifier):
        with self._lock:
            row = self._workers.get(identifier)
            return self._view(identifier, row) if row else None

    def start(self, name):
        with self._lock:
            active = sum(1 for w in self._workers.values() if w["process"].poll() is None)
            if active >= 2:
                raise WorkerLimitError("Deux workers simultanes maximum")
            process = subprocess.Popen(
                [sys.executable, str(_WORKER)], cwd=str(_ROOT),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            identifier = str(uuid.uuid4())[:8]
            row = {"name": name, "process": process}
            self._workers[identifier] = row
            return self._view(identifier, row)

    def stop(self, identifier):
        with self._lock:
            row = self._workers.pop(identifier, None)
            if row is None:
                return False
            process = row["process"]
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
            return True

    def cleanup(self):
        with self._lock:
            for identifier in list(self._workers):
                self.stop(identifier)


manager = WorkerManager()
