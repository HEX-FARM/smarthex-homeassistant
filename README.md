# SmartHex für Home Assistant

Bindet den **SmartHex-Hub** (Pflanzen-Klima + Bodenfeuchte) in Home Assistant ein. Alles lokal:
kein Cloud-Konto, kein MQTT-Broker, keine YAML.

## Was du bekommst

Pro Hub ein Gerät **„SmartHex <ID>“** mit:

| Sensor | Beispiel |
|---|---|
| Temperatur, Luftfeuchtigkeit, VPD | 17,0 °C · 47 % · 1,03 kPa |
| Boden *Port* oben / Mitte / unten (Zonen der DryWet-Sonde) | 78 % · 100 % · 83 % |
| Pflanzenzustand | Alles gut · Durstig – gießen · Staunässe · Zu kalt … |
| Nass seit (*Port*) | 0,0 h |
| Diagnose: Signalstärke, letzter Neustart (+ Grund), letzter Absturz, Kalibrierung | |
| Abgeschaltet, bei Bedarf einschaltbar: Kapazität je Zone (pF), freier Speicher | |

Sonden, die später angesteckt werden, erscheinen automatisch. Nach einem Firmware-Update
zieht das Gerät die neue Version von selbst nach.

## Installation

**Mit HACS:** HACS → ⋮ → *Benutzerdefinierte Repositories* →
`https://github.com/HEX-FARM/smarthex-homeassistant`, Typ *Integration* → *Hinzufügen* →
„SmartHex“ suchen → *Herunterladen* → Home Assistant neu starten.

**Von Hand:** Den Ordner `custom_components/smarthex` nach `<config>/custom_components/`
kopieren und Home Assistant neu starten.

## Einrichten

1. Hub wie gewohnt ins WLAN bringen (Setup-Modus, Web-Seite).
2. Home Assistant meldet unter *Einstellungen → Geräte & Dienste* von selbst
   **„Neues Gerät gefunden: SmartHex …“** → *Hinzufügen* → fertig.
3. Kein Fund (z. B. Home Assistant in Docker ohne Host-Netzwerk)? *Integration hinzufügen →
   SmartHex* und die IP-Adresse des Hubs eingeben.

Abgefragt wird alle 30 s `http://<hub>/api/status`. Eine neue IP-Adresse des Hubs übernimmt
Home Assistant über die automatische Erkennung selbst.

## Voraussetzungen

- Home Assistant 2025.2 oder neuer
- Hub-Firmware `smarthex-rs` (meldet sich per mDNS als `_smarthex._tcp`)

## Entwicklung

```sh
uv venv --python 3.13 ~/.cache/smarthex-rs/ha-venv
VIRTUAL_ENV=~/.cache/smarthex-rs/ha-venv uv pip install pytest-homeassistant-custom-component
cd homeassistant && PYTHONDONTWRITEBYTECODE=1 ~/.cache/smarthex-rs/ha-venv/bin/python -m pytest -p no:cacheprovider
```

Die Testdaten (`tests/fixtures/status.json`) sind ein echter Status des Hubs mit
neutralisierten Netzwerkdaten.
