# -*- coding: utf-8 -*-
"""
Surveillance de la température du processeur.

Toutes les 10 secondes on lit le capteur. Si la température reste au-dessus de la limite
pendant plus de N minutes d'affilée, on enlève des cœurs au traducteur (et on recommence à
compter). Les réglages sont dans config.json.
"""
import glob, threading, time

def capteur():
    """Chemin du capteur du processeur (k10temp pour AMD, coretemp pour Intel), ou None."""
    for dossier in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            nom = open(dossier + "/name").read().strip()
        except OSError:
            continue
        if nom in ("k10temp", "coretemp", "zenpower"):
            return dossier + "/temp1_input"
    return None

def lire(chemin):
    return int(open(chemin).read()) / 1000          # le capteur donne des millièmes de degré

class Regulateur:
    def __init__(self, config):
        self.threads = config["threads"]
        self.mini = config["threads_minimum"]
        self.limite = config["temperature_max"]
        self.duree = config["minutes_avant_reduction"] * 60
        self.chemin = capteur()
        if self.chemin is None:
            print("Capteur de température introuvable : pas de réduction automatique.", flush=True)
            return
        threading.Thread(target=self._surveiller, daemon=True).start()

    def _surveiller(self):
        debut_chaud = None
        while True:
            try:
                t = lire(self.chemin)
            except (OSError, ValueError):
                t = 0
            if t <= self.limite:
                debut_chaud = None
            elif debut_chaud is None:
                debut_chaud = time.monotonic()
            elif time.monotonic() - debut_chaud > self.duree and self.threads > self.mini:
                self.threads = max(self.mini, self.threads - 2)
                print(f"[température] {t:.0f} °C depuis plus de {self.duree // 60:.0f} min : "
                      f"on passe à {self.threads} cœurs", flush=True)
                debut_chaud = None
            time.sleep(10)
