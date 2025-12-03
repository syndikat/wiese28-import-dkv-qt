# DKV2-Import über Excel-Tabellen #

Dieses Programm hilft dabei, Darlehensdaten aus anderen Programmen oder Tabellen nach DKV2 zu
importieren.

## Installation ##

### Voraussetzungen ###

- Das Import-Programm wurde bislang nur auf Linux getestet.  *Theoretisch* sollte es auch auf
  Windows und MacOS funktionieren, gerne mit Erfahrungsberichten melden.
- Der DKV2-Import ist mit Python, SqlAlchemy und PyQt6 geschrieben.  Diese Abhängigkeiten werden bei
  der Installation automatisch mit installiert.

### Installation aus dem Git-Repository ###

Hierfür wird neben Python noch `git` benötigt.

```sh
# Quellcode herunterladen
git clone https://gitlab.com/wiese28/import-dkv-qt.git

# In das Quellcode-Verzeichnis gehen
cd import-dkv-qt

# Virtualenv einrichten (stark empfohlen)
python3 -m venv .venv
source .venv/bin/activate

# Programm installieren
pip install .
```

### Installation aus pypi ###

*Fehlt noch.*

## Programmbenutzung ##

### Das Programm starten ###

```sh
# In das Quellverzeichnis gehen
source .venv/bin/activate

# Programm starten
dkv2-import
```
