"""Bot IA : 7 stratégies, 10 cryptos sélectionnées par le scanner, filtres de marché,
arrêt définitif à -20 %.

Usage :
    python -m bot.scan            # 1) choisir les cryptos et stratégies (selection.json)
    python -m bot.ia              # 2) lancer le bot (mode simulation par défaut)
    python -m bot.ia --once       # une seule vérification
    python -m bot.ia --status     # capital, positions, trades
    python -m bot.ia --close      # tout vendre maintenant
    python -m bot.ia --reset      # repartir de zéro (efface ia_state.json)

Le tableau de bord (à filmer) est mis à jour dans dashboard.html à chaque minute.
Arrêt immédiat : crée un fichier nommé STOP dans le dossier.
"""
import argparse
import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import pandas as pd

from .broker import fetch_candles
from .config import Config
from .marche import Market
from .scan import SELECTION_FILE
from .strategies import BY_KEY, atr, signals

STATE_FILE = "ia_state.json"
POLL_SECONDS = 60
FEE = 0.004  # frais simulés en mode paper (Kraken, ordre au marché)

log = logging.getLogger("bot")


@dataclass
class IAConfig:
    mode: str = "paper"
    exchange: str = "kraken"
    api_key: str = ""
    api_secret: str = ""
    api_password: str = ""
    budget: float = 100.0
    objectif: float = 200.0
    max_positions: int = 3
    arret_pct: float = 20.0
    news_pause_hours: float = 6.0
    news_alert_min: int = 2
    greed_max: int = 85
    whales: bool = True
    whales_btc_share: float = 0.75

    @property
    def live(self) -> bool:
        return self.mode == "live"


def load_ia_config(env_file: str = ".env") -> IAConfig:
    from dotenv import load_dotenv

    load_dotenv(env_file)
    g = os.getenv
    cfg = IAConfig(
        mode=g("MODE", "paper").strip().lower(),
        exchange=g("EXCHANGE", "kraken").strip().lower(),
        api_key=g("API_KEY", "").strip(),
        api_secret=g("API_SECRET", "").strip(),
        api_password=g("API_PASSWORD", "").strip(),
        budget=float(g("BUDGET", 100)),
        objectif=float(g("OBJECTIF", 200)),
        max_positions=int(g("MAX_POSITIONS", 3)),
        arret_pct=float(g("ARRET_PERTE_PCT", 20)),
        news_pause_hours=float(g("ACTUS_PAUSE_HEURES", 6)),
        news_alert_min=int(g("ACTUS_ALERTES_MIN", 2)),
        greed_max=int(g("AVIDITE_MAX", 85)),
        whales=g("GROS_TRADERS", "true").strip().lower() == "true",
        whales_btc_share=float(g("GROS_TRADERS_BTC_BAISSE", 0.75)),
    )
    if cfg.mode not in ("paper", "live"):
        raise ValueError("MODE doit valoir 'paper' ou 'live'")
    if cfg.live and not (cfg.api_key and cfg.api_secret):
        raise ValueError("MODE=live nécessite API_KEY et API_SECRET dans .env")
    if not 0 < cfg.arret_pct < 100:
        raise ValueError("ARRET_PERTE_PCT doit être entre 1 et 99")
    return cfg


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_selection() -> dict:
    if not os.path.exists(SELECTION_FILE):
        raise SystemExit("Pas de selection.json : lance d'abord le scanner (python -m bot.scan)")
    with open(SELECTION_FILE, encoding="utf-8") as f:
        sel = json.load(f)
    if not sel["selection"]:
        raise SystemExit("Le dernier scan n'a gardé aucune crypto : le bot n'a rien à trader.")
    return sel


def candles(ex, symbol: str, tf: str) -> pd.DataFrame:
    """Bougies clôturées de Kraken (2h = bougies 1h regroupées : Kraken n'a pas de 2h)."""
    if tf != "2h":
        return fetch_candles(ex, symbol, tf, 720)
    df = fetch_candles(ex, symbol, "1h", 720)
    out = (df.set_index("ts").resample("2h")
           .agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
           .dropna().reset_index())
    # la dernière bougie 2h n'est complète que si sa 2e heure est clôturée
    if df["ts"].iloc[-1].hour % 2 == 0:
        out = out.iloc[:-1]
    return out.reset_index(drop=True)


class Orders:
    """Achats/ventes : simulés (paper) ou réels (live, ordres au marché)."""

    def __init__(self, cfg: IAConfig, ex):
        self.cfg, self.ex = cfg, ex

    def buy(self, symbol: str, spend: float, price: float) -> tuple[float, float, float]:
        """Renvoie (quantité, prix moyen, euros dépensés frais compris)."""
        if not self.cfg.live:
            qty = spend / (price * (1 + FEE))
            log.info("[PAPER] ACHAT %.8f %s @ %.6g", qty, symbol, price)
            return qty, price, spend
        free = float(self.ex.fetch_balance()["free"].get("EUR", 0) or 0)
        spend = min(spend, free * 0.99)
        qty, avg = self._market(symbol, "buy", spend / (price * (1 + FEE)))
        return qty, avg, qty * avg * (1 + FEE)

    def sell(self, symbol: str, qty: float, price: float) -> tuple[float, float, float]:
        """Renvoie (quantité, prix moyen, euros reçus frais déduits)."""
        if not self.cfg.live:
            log.info("[PAPER] VENTE %.8f %s @ %.6g", qty, symbol, price)
            return qty, price, qty * price * (1 - FEE)
        base = symbol.split("/")[0]
        qty = min(qty, float(self.ex.fetch_balance()["free"].get(base, 0) or 0))
        qty, avg = self._market(symbol, "sell", qty)
        return qty, avg, qty * avg * (1 - FEE)

    def _market(self, symbol, side, qty):
        amount = float(self.ex.amount_to_precision(symbol, qty))
        order = self.ex.create_order(symbol, "market", side, amount)
        try:
            order = self.ex.fetch_order(order["id"], symbol)
        except Exception:
            pass
        filled = float(order.get("filled") or amount)
        avg = float(order.get("average") or order.get("price") or self.ex.fetch_ticker(symbol)["last"])
        log.info("[LIVE] %s %.8f %s @ %.6g", side.upper(), filled, symbol, avg)
        return filled, avg

    def tradable(self, symbol: str, qty: float, price: float) -> bool:
        limits = self.ex.market(symbol).get("limits", {}) or {}
        return (qty >= ((limits.get("amount") or {}).get("min") or 0)
                and qty * price >= ((limits.get("cost") or {}).get("min") or 0))


class IABot:
    def __init__(self, cfg: IAConfig, ex=None, market: Market | None = None):
        self.cfg = cfg
        self.sel = load_selection()
        self.picks = {c["symbol"]: c for c in self.sel["selection"]}
        self.state = self._load()
        if ex is None:
            from .broker import make_exchange

            base_cfg = Config(mode=cfg.mode, exchange=cfg.exchange, api_key=cfg.api_key,
                              api_secret=cfg.api_secret, api_password=cfg.api_password,
                              symbols=tuple(self.picks))
            ex = make_exchange(base_cfg, authenticated=cfg.live)
        self.ex = ex
        self.orders = Orders(cfg, ex)
        self.market = market or Market(cfg, [c["base"] for c in self.sel["selection"]] + ["BTC"],
                                       self.state.setdefault("marche", {}))

    # ----------------------------------------------------------- état
    def _load(self) -> dict:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, encoding="utf-8") as f:
                st = json.load(f)
        else:
            st = {}
        st.setdefault("debut", now())
        st.setdefault("cash", self.cfg.budget)
        st.setdefault("plus_haut", self.cfg.budget)
        st.setdefault("positions", {})
        st.setdefault("derniere_bougie", {})
        st.setdefault("trades", [])
        st.setdefault("journal", [])
        st.setdefault("courbe", [])
        st.setdefault("arret_definitif", None)
        return st

    def save(self):
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=1, default=str, ensure_ascii=False)
        os.replace(tmp, STATE_FILE)

    def note(self, msg: str):
        log.info(msg)
        self.state["journal"] = (self.state["journal"] + [{"date": now(), "texte": msg}])[-60:]

    @property
    def positions(self) -> dict:
        return self.state["positions"]

    def equity(self, prices: dict) -> float:
        return self.state["cash"] + sum(p["qty"] * prices.get(s, p["entry"]) for s, p in self.positions.items())

    def day(self) -> int:
        start = datetime.fromisoformat(self.state["debut"])
        return (datetime.now(timezone.utc) - start).days

    # ----------------------------------------------------------- ordres
    def open(self, symbol: str, price: float, atr_now: float, prices: dict):
        pick = self.picks[symbol]
        spend = min(self.equity(prices) / self.cfg.max_positions, self.state["cash"])
        if spend <= 1 or not self.orders.tradable(symbol, spend / price, price):
            self.note(f"{symbol} : signal d'achat mais montant trop petit pour Kraken ({spend:.2f} €)")
            return
        qty, avg, cost = self.orders.buy(symbol, spend, price)
        p = pick["params"]
        self.state["cash"] -= cost
        self.positions[symbol] = {
            "qty": qty, "entry": avg, "cout": cost, "ouvert_le": now(),
            "strategie": pick["strategy"], "tf": pick["timeframe"], "bougies": 0,
            "stop": avg - p["sl"] * atr_now, "objectif": avg + p["tp"] * atr_now if p["tp"] else None,
            "duree_max": p["hold"],
        }
        self.note(f"ACHAT {symbol} ({BY_KEY[pick['strategy']].name}) : {cost:.2f} € à {avg:.6g} "
                  f"| stop {self.positions[symbol]['stop']:.6g}")

    def close(self, symbol: str, price: float, reason: str):
        pos = self.positions.get(symbol)
        if not pos:
            return
        qty, avg, got = self.orders.sell(symbol, pos["qty"], price)
        self.state["cash"] += got
        pnl = got - pos["cout"]
        self.state["trades"].append({"symbol": symbol, "strategie": pos["strategie"], "achat": pos["entry"],
                                     "vente": avg, "resultat": round(pnl, 2),
                                     "resultat_pct": round(pnl / pos["cout"] * 100, 2), "raison": reason,
                                     "ouvert_le": pos["ouvert_le"], "ferme_le": now()})
        del self.positions[symbol]
        self.note(f"VENTE {symbol} ({reason}) : {got:.2f} € reçus | résultat {pnl:+.2f} €")

    def stop_forever(self, eq: float, prices: dict):
        for s in list(self.positions):
            self.close(s, prices[s], "arrêt d'urgence")
        self.state["arret_definitif"] = {"date": now(), "capital": round(self.state["cash"], 2)}
        self.note(f"ARRÊT TOTAL : perte de {self.cfg.arret_pct:g} % atteinte. Tout est vendu, le bot s'arrête pour de bon.")

    # ----------------------------------------------------------- boucle
    def prices(self) -> dict:
        syms = list(self.picks)
        try:
            t = self.ex.fetch_tickers(syms)
            return {s: float(t[s]["last"]) for s in syms if s in t and t[s].get("last")}
        except Exception:
            return {s: float(self.ex.fetch_ticker(s)["last"]) for s in syms}

    def step(self):
        if self.state["arret_definitif"]:
            return
        try:
            self.market.refresh()
        except Exception as e:
            log.info("Filtres de marché indisponibles (%s)", e)
        prices = self.prices()

        # 1) sécurité globale : -20 % depuis le plus haut = arrêt définitif
        eq = self.equity(prices)
        self.state["plus_haut"] = max(self.state["plus_haut"], eq)
        if eq <= self.state["plus_haut"] * (1 - self.cfg.arret_pct / 100):
            self.stop_forever(eq, prices)
            return

        # 2) stops et objectifs des positions ouvertes (vérifiés chaque minute)
        for s, pos in list(self.positions.items()):
            p = prices.get(s)
            if p is None:
                continue
            if p <= pos["stop"]:
                self.close(s, p, "stop de perte")
            elif pos["objectif"] and p >= pos["objectif"]:
                self.close(s, p, "objectif atteint")

        # 3) signaux des stratégies, à la clôture de chaque bougie
        danger = self.market.danger()
        self.state["danger"] = danger
        for s, pick in self.picks.items():
            try:
                df = candles(self.ex, s, pick["timeframe"])
            except Exception as e:
                log.info("%s : bougies indisponibles (%s)", s, e)
                continue
            last = str(df["ts"].iloc[-1])
            if self.state["derniere_bougie"].get(s) == last:
                continue
            self.state["derniere_bougie"][s] = last
            entry, exit_ = signals(df, pick["strategy"], pick["params"])
            pos = self.positions.get(s)
            price = prices.get(s, float(df["close"].iloc[-1]))
            if pos:
                pos["bougies"] += 1
                if exit_[-1]:
                    self.close(s, price, "signal de vente")
                elif pos["duree_max"] and pos["bougies"] >= pos["duree_max"]:
                    self.close(s, price, "durée max atteinte")
                continue
            if not entry[-1]:
                continue
            name = BY_KEY[pick["strategy"]].name
            if danger:
                self.note(f"{s} : signal « {name} » ignoré — danger : {danger}")
            elif (why := self.market.blocked(pick["base"])):
                self.note(f"{s} : signal « {name} » ignoré — {why}")
            elif len(self.positions) >= self.cfg.max_positions:
                self.note(f"{s} : signal « {name} » ignoré — déjà {self.cfg.max_positions} cryptos détenues")
            else:
                self.open(s, price, float(atr(df).iloc[-1]), prices)

        eq = self.equity(prices)
        self.state["plus_haut"] = max(self.state["plus_haut"], eq)
        self.state["dernier_capital"] = round(eq, 2)
        self.state["prix"] = prices
        hour = now()[:13]
        if not self.state["courbe"] or self.state["courbe"][-1][0][:13] != hour:
            self.state["courbe"] = (self.state["courbe"] + [[now(), round(eq, 2)]])[-24 * 120:]

    def run(self, once=False):
        if self.state["arret_definitif"]:
            log.warning("Le bot a été arrêté définitivement le %s (perte de %g %%). "
                        "Pour repartir de zéro : python -m bot.ia --reset", self.state["arret_definitif"]["date"][:10],
                        self.cfg.arret_pct)
            return
        log.info("Démarrage bot IA — mode %s | %d cryptos | budget %.2f € | objectif %.2f € | arrêt à -%g %%",
                 self.cfg.mode.upper(), len(self.picks), self.cfg.budget, self.cfg.objectif, self.cfg.arret_pct)
        from .dashboard import write_dashboard

        opened = once
        while True:
            if os.path.exists("STOP"):
                log.warning("Fichier STOP détecté : arrêt du bot (les positions sont conservées)")
                break
            try:
                self.step()
                self.save()
                write_dashboard(self)
                if not opened:  # ouvre le tableau de bord dans le navigateur au démarrage
                    import webbrowser

                    webbrowser.open("file://" + os.path.abspath("dashboard.html"))
                    opened = True
            except Exception as e:
                log.error("Erreur : %s — nouvel essai dans %d s", e, POLL_SECONDS)
            if once or self.state["arret_definitif"]:
                break
            time.sleep(POLL_SECONDS)

    def status(self):
        prices = self.prices()
        eq = self.equity(prices)
        print(f"Jour {self.day()} | mode {self.cfg.mode} | capital {eq:.2f} € "
              f"(départ {self.cfg.budget:.2f} €, objectif {self.cfg.objectif:.2f} €) | {eq / self.cfg.budget * 100 - 100:+.1f} %")
        print(f"Liquide : {self.state['cash']:.2f} € | plus haut {self.state['plus_haut']:.2f} € "
              f"| arrêt total si < {self.state['plus_haut'] * (1 - self.cfg.arret_pct / 100):.2f} €")
        if self.state["arret_definitif"]:
            print(f"ARRÊTÉ DÉFINITIVEMENT le {self.state['arret_definitif']['date'][:16]}")
        for s, p in self.positions.items():
            v = p["qty"] * prices.get(s, p["entry"])
            print(f"  {s:10} {BY_KEY[p['strategie']].name:24} {v:7.2f} € ({v - p['cout']:+.2f} €)")
        t = self.state["trades"]
        print(f"Trades terminés : {len(t)} | gagnants {sum(x['resultat'] > 0 for x in t)} "
              f"| résultat {sum(x['resultat'] for x in t):+.2f} €")
        for x in t[-10:]:
            print(f"  {x['ferme_le'][:16]} {x['symbol']:10} {x['resultat']:+7.2f} € ({x['raison']})")


def setup_logging():
    os.makedirs("logs", exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    log.setLevel(logging.INFO)
    for h in (logging.StreamHandler(sys.stdout), logging.FileHandler("logs/ia.log", encoding="utf-8")):
        h.setFormatter(fmt)
        log.addHandler(h)


def main():
    p = argparse.ArgumentParser(description="Bot IA")
    p.add_argument("--once", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--close", action="store_true")
    p.add_argument("--reset", action="store_true")
    args = p.parse_args()
    setup_logging()
    if args.reset:
        if os.path.exists(STATE_FILE):
            os.replace(STATE_FILE, STATE_FILE + ".ancien")
        print("Remis à zéro (ancien état gardé dans ia_state.json.ancien). Jour 0 au prochain lancement.")
        return
    cfg = load_ia_config()
    if cfg.live and not args.status:
        log.warning("MODE LIVE : des ordres RÉELS vont être passés sur %s", cfg.exchange)
    bot = IABot(cfg)
    if args.status:
        bot.status()
    elif args.close:
        prices = bot.prices()
        for s in list(bot.positions):
            bot.close(s, prices[s], "fermeture manuelle")
        bot.save()
    else:
        bot.run(once=args.once)


if __name__ == "__main__":
    main()
