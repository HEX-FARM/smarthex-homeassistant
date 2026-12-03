"""Konstanten der SmartHex-Integration."""

from datetime import timedelta
import logging

DOMAIN = "smarthex"
LOGGER = logging.getLogger(__package__)

# Der Hub misst alle 2 s; für Home Assistant reichen 30 s (Verlauf/Recorder).
SCAN_INTERVAL = timedelta(seconds=30)
TIMEOUT = 10

MANUFACTURER = "HEX-GROW"
MODELS = {"hub-rev1": "SmartHex Hub Rev 1"}

# Pflanzenzustand – Schlüssel aus /api/status „state“ (smarthex-core PlantState)
PLANT_STATES = ["ok", "thirsty", "soggy", "hot", "cold", "dryair", "humid", "calib", "nosensor"]

# Kalibrierstand der Bodensonde: Bit 0 = trocken (Luft), Bit 1 = nass (Wasser)
CALIBRATION = {0: "none", 1: "dry", 2: "wet", 3: "full"}

# Zonen der DryWet-Sonde: Z1 oben … Z3 unten
ZONES = 3
