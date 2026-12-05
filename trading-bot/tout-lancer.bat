@echo off
cd /d "%~dp0"
echo === Installation du bot IA (simulation, aucun ordre reel) ===
if not exist .venv (
  py -V:3.13 -m venv .venv || py -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate
python -m pip install -q -r requirements.txt
if not exist .env copy .env.example .env
if not exist selection.json (
  echo === Scan des cryptos : 15 a 40 minutes la premiere fois ===
  python -m bot.scan
)
echo === Lancement du bot IA ===
python -m bot.ia
pause
