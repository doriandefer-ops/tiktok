"""Ce que le bot lit avant d'acheter : actus, indice Peur & Avidité, gros traders.

- Actus : flux RSS publics (Cointelegraph, CoinDesk, Cryptoast, Journal du Coin).
  Une actu « alerte » (piratage, faillite, krach, interdiction, droits de douane...)
  met les achats en pause. Une alerte qui cite une crypto ne bloque que celle-ci.
  Les articles qui parlent de Trump sont marqués (ses posts font bouger le marché
  et la presse crypto les reprend en quelques minutes).
- Peur & Avidité : api.alternative.me (0 = peur extrême, 100 = avidité extrême).
- Gros traders : les 30 traders Hyperliquid qui ont le plus gagné ce mois-ci.
  Pour chaque crypto : combien sont à la hausse / à la baisse, et pour quel montant.

Aucune clé API n'est nécessaire. Si une source ne répond pas, le bot continue sans elle.
"""
import json
import logging
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

log = logging.getLogger("bot")
UA = {"User-Agent": "Mozilla/5.0 (bot de trading perso)"}

FEEDS = {
    "Cointelegraph": "https://cointelegraph.com/rss",
    "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "Cryptoast": "https://cryptoast.fr/feed/",
    "Journal du Coin": "https://journalducoin.com/feed/",
}
ALERT_WORDS = [
    # anglais
    "hack", "hacked", "exploit", "drained", "stolen", "bankrupt", "insolven", "collapse", "crash", "plunge",
    "liquidations", "sues", "lawsuit", "ban ", "bans ", "banned", "depeg", "halt", "suspends withdrawals",
    "emergency", "tariff", "war ", "sell-off", "selloff", "capitulat", "nosedive", "margin call",
    # français
    "piratage", "piraté", "faille", "volé", "faillite", "effondre", "krach", "chute brutale", "s'écroule",
    "plonge", "dégringol", "liquidations", "poursuit", "interdi", "gel des retraits", "urgence", "droits de douane", "guerre",
]
NAMES = {"BTC": ["bitcoin"], "ETH": ["ethereum", "ether "], "SOL": ["solana"], "XRP": ["xrp", "ripple"],
         "DOGE": ["dogecoin"], "ADA": ["cardano"], "HYPE": ["hyperliquid"], "BNB": ["bnb", "binance coin"],
         "AVAX": ["avalanche"], "DOT": ["polkadot"], "LINK": ["chainlink"], "SUI": ["sui "], "TRX": ["tron"],
         "LTC": ["litecoin"], "PEPE": ["pepe"], "SHIB": ["shiba"], "TON": ["toncoin", "ton "]}


def _http(url: str, data: dict | None = None, timeout: int = 30):
    body = json.dumps(data).encode() if data is not None else None
    headers = dict(UA, **({"Content-Type": "application/json"} if body else {}))
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------ actus
def classify(title: str, bases: list[str]) -> dict:
    """Est-ce une alerte ? Quelle(s) crypto(s) ? Parle de Trump ?"""
    t = f" {title.lower()} "
    alert = any(w in t for w in ALERT_WORDS)
    coins = [b for b in bases if re.search(rf"\b{re.escape(b.lower())}\b", t)
             or any(n in t for n in NAMES.get(b, []))]
    return {"alerte": alert, "cryptos": coins, "trump": "trump" in t,
            # alerte générale (aucune crypto citée) ou sur le Bitcoin = tout le marché est concerné
            "marche": alert and (not coins or "BTC" in coins)}


def fetch_news(bases: list[str], max_per_feed: int = 15) -> list[dict]:
    items = []
    for source, url in FEEDS.items():
        try:
            root = ET.fromstring(_http(url))
        except Exception as e:
            log.info("Actus %s indisponibles (%s)", source, e)
            continue
        for it in root.iter("item"):
            title = (it.findtext("title") or "").strip()
            try:
                when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
            except Exception:
                continue
            items.append({"source": source, "titre": title, "date": when.isoformat(timespec="minutes"),
                          "lien": (it.findtext("link") or "").strip(), **classify(title, bases)})
            if sum(i["source"] == source for i in items) >= max_per_feed:
                break
    return sorted(items, key=lambda i: i["date"], reverse=True)


# ------------------------------------------------------------------ peur & avidité
def fetch_fear_greed() -> dict | None:
    try:
        d = json.loads(_http("https://api.alternative.me/fng/?limit=1"))["data"][0]
    except Exception as e:
        log.info("Indice Peur & Avidité indisponible (%s)", e)
        return None
    return {"valeur": int(d["value"]), "texte": FR_FNG.get(d["value_classification"], d["value_classification"])}


FR_FNG = {"Extreme Fear": "peur extrême", "Fear": "peur", "Neutral": "neutre",
          "Greed": "avidité", "Extreme Greed": "avidité extrême"}


# ------------------------------------------------------------------ gros traders
def fetch_whales(top: int = 30, min_account: float = 100_000) -> dict | None:
    """Positions des meilleurs traders Hyperliquid du mois : {crypto: {hausse, baisse, montant_hausse, ...}}."""
    try:
        rows = json.loads(_http("https://stats-data.hyperliquid.xyz/Mainnet/leaderboard", timeout=120))["leaderboardRows"]
    except Exception as e:
        log.info("Classement Hyperliquid indisponible (%s)", e)
        return None

    def month_pnl(r):
        return float(dict(r["windowPerformances"]).get("month", {}).get("pnl", 0))

    rows = [r for r in rows if float(r.get("accountValue", 0)) >= min_account]
    best = sorted(rows, key=month_pnl, reverse=True)[:top]
    coins = {}
    for r in best:
        try:
            st = json.loads(_http("https://api.hyperliquid.xyz/info", {"type": "clearinghouseState", "user": r["ethAddress"]}))
        except Exception:
            continue
        for ap in st.get("assetPositions", []):
            pos = ap.get("position", {})
            size, value = float(pos.get("szi", 0)), abs(float(pos.get("positionValue", 0)))
            if size == 0:
                continue
            c = coins.setdefault(pos["coin"], {"hausse": 0, "baisse": 0, "montant_hausse": 0.0, "montant_baisse": 0.0})
            side = "hausse" if size > 0 else "baisse"
            c[side] += 1
            c["montant_" + side] += value
        time.sleep(0.2)
    return {"traders": len(best), "date": datetime.now(timezone.utc).isoformat(timespec="minutes"), "cryptos": coins}


def whales_bearish(whales: dict | None, base: str, min_traders: int = 3, share: float = 0.65) -> bool:
    """True si la majorité (en montant) des gros traders parie sur la BAISSE de cette crypto."""
    if not whales:
        return False
    c = whales["cryptos"].get(base)
    if not c or c["hausse"] + c["baisse"] < min_traders:
        return False
    total = c["montant_hausse"] + c["montant_baisse"]
    return total > 0 and c["montant_baisse"] / total >= share


# ------------------------------------------------------------------ décision
class Market:
    """Garde les infos à jour (chacune à son rythme) et dit si on a le droit d'acheter."""

    def __init__(self, cfg, bases: list[str], store: dict):
        self.cfg, self.bases, self.store = cfg, bases, store  # store = state["marche"], sauvegardé

    def refresh(self, force: bool = False):
        now = time.time()
        last = self.store.setdefault("maj", {})
        if force or now - last.get("actus", 0) > 10 * 60:
            news = fetch_news(self.bases)
            if news:
                self.store["actus"] = news[:40]
            last["actus"] = now
        if force or now - last.get("peur", 0) > 60 * 60:
            fg = fetch_fear_greed()
            if fg:
                self.store["peur"] = fg
            last["peur"] = now
        if self.cfg.whales and (force or now - last.get("baleines", 0) > 4 * 3600):
            w = fetch_whales()
            if w:
                self.store["baleines"] = w
            last["baleines"] = now

    def recent_alerts(self) -> list[dict]:
        limit = datetime.now(timezone.utc).timestamp() - self.cfg.news_pause_hours * 3600
        return [n for n in self.store.get("actus", [])
                if n["alerte"] and datetime.fromisoformat(n["date"]).timestamp() >= limit]

    def danger(self) -> str | None:
        """Raison de mettre TOUS les achats en pause, ou None."""
        alerts = [n for n in self.recent_alerts() if n["marche"]]
        if len(alerts) >= self.cfg.news_alert_min:
            return f"{len(alerts)} actus alarmantes : « {alerts[0]['titre'][:80]} »"
        fg = self.store.get("peur")
        if fg and fg["valeur"] >= self.cfg.greed_max:
            return f"avidité extrême ({fg['valeur']}/100) : le marché est trop euphorique"
        if whales_bearish(self.store.get("baleines"), "BTC", share=self.cfg.whales_btc_share):
            return "les gros traders parient sur la baisse du Bitcoin"
        return None

    def blocked(self, base: str) -> str | None:
        """Raison de ne pas acheter CETTE crypto, ou None."""
        for n in self.recent_alerts():
            if base in n["cryptos"]:
                return f"actu alarmante sur {base} : « {n['titre'][:80]} »"
        if whales_bearish(self.store.get("baleines"), base):
            return f"les gros traders parient sur la baisse de {base}"
        return None
