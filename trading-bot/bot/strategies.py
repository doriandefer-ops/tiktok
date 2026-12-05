"""Les 7 stratégies du bot IA (achat seulement, sans levier).

Chaque stratégie donne, pour chaque bougie CLÔTURÉE :
- entry : True = signal d'achat (on achète à l'ouverture de la bougie suivante)
- exit  : True = signal de vente (on vend à l'ouverture de la bougie suivante)
Et chaque réglage précise sa protection :
- sl  : stop de perte, en multiple de l'ATR (volatilité moyenne) sous le prix d'achat
- tp  : objectif de gain, en multiple de l'ATR (None = on laisse courir)
- hold: durée max d'une position, en bougies (None = illimitée)

Aucune stratégie ne regarde les bougies futures (testé dans tests/test_ia.py).
"""
from dataclasses import dataclass, field
from itertools import product

import numpy as np
import pandas as pd

TIMEFRAMES = ("1h", "2h", "4h")


# ----------------------------------------------------------------- indicateurs
def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / down.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(100)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev = df["close"].shift()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def bollinger(close: pd.Series, n: int = 20, k: float = 2.0):
    mid = close.rolling(n).mean()
    sd = close.rolling(n).std(ddof=0)
    return mid - k * sd, mid, mid + k * sd


# ----------------------------------------------------------------- stratégies
def depart_apres_calme(df, p):
    """Le prix dort (bandes de Bollinger très serrées), puis sort par le haut."""
    low, mid, up = bollinger(df["close"], 20, 2)
    width = (up - low) / mid
    calm = width <= width.rolling(p["fenetre"]).quantile(p["q"])
    entry = calm.astype(float).rolling(6).max().shift().eq(1) & (df["close"] > up)
    exit_ = df["close"] < mid
    return entry, exit_


def suivi_de_tendance(df, p):
    """La moyenne rapide passe au-dessus de la lente : on suit la tendance."""
    fast, slow = ema(df["close"], p["rapide"]), ema(df["close"], p["lente"])
    up = fast > slow
    return up & ~up.shift(fill_value=False), ~up


def rebond_bande_basse(df, p):
    """Le prix passe sous la bande basse de Bollinger puis remonte au-dessus."""
    low, mid, _ = bollinger(df["close"], 20, p["k"])
    entry = (df["close"] > low) & (df["close"].shift() < low.shift())
    if p["filtre_tendance"]:
        entry &= df["close"] > ema(df["close"], 200)
    return entry, df["close"] >= mid


def achat_des_creux(df, p):
    """Tendance de fond haussière + gros repli (RSI bas) : on achète le creux."""
    r = rsi(df["close"])
    entry = (df["close"] > ema(df["close"], p["tendance"])) & (r < p["rsi"])
    return entry, r > 55


def cassure_plus_haut(df, p):
    """Le prix casse son plus haut des N dernières bougies."""
    hh = df["high"].rolling(p["n"]).max().shift()
    entry = df["close"] > hh
    if p["volume"]:
        entry &= df["volume"] > 1.5 * df["volume"].rolling(20).mean()
    exit_ = df["close"] < df["low"].rolling(p["n"] // 2).min().shift()
    return entry, exit_


def rebond_rapide(df, p):
    """Chute brutale en quelques bougies : on vise un petit rebond."""
    drop = df["close"] / df["close"].shift(p["k"]) - 1
    entry = drop <= -p["chute"]
    return entry, pd.Series(False, index=df.index)


def elan_volume(df, p):
    """Grosse bougie verte avec beaucoup plus de volume que d'habitude."""
    ret = df["close"] / df["open"] - 1
    entry = (ret >= p["hausse"]) & (df["volume"] >= p["vol"] * df["volume"].rolling(20).mean().shift())
    return entry, pd.Series(False, index=df.index)


@dataclass
class Strategy:
    key: str
    name: str
    description: str
    fn: callable
    grid: dict = field(default_factory=dict)

    def combos(self) -> list[dict]:
        keys = list(self.grid)
        return [dict(zip(keys, v)) for v in product(*self.grid.values())]


STRATEGIES = [
    Strategy("calme", "Départ après calme", "le prix dort puis démarre", depart_apres_calme,
             {"fenetre": [120], "q": [0.1, 0.2], "sl": [1.5, 2.5], "tp": [3, 5], "hold": [None]}),
    Strategy("tendance", "Suivi de tendance", "suit les grandes tendances", suivi_de_tendance,
             {"rapide_lente": [(12, 26), (20, 50), (50, 100), (50, 200)], "sl": [2, 4], "tp": [None], "hold": [None]}),
    Strategy("bande_basse", "Rebond sur bande basse", "achète quand le prix revient dans sa zone", rebond_bande_basse,
             {"k": [2.0, 2.5], "filtre_tendance": [False, True], "sl": [1.5, 2.5], "tp": [None], "hold": [None]}),
    Strategy("creux", "Achat des creux", "achète les replis dans une tendance haussière", achat_des_creux,
             {"tendance": [100, 200], "rsi": [25, 30, 35], "sl": [2, 3], "tp": [None], "hold": [None]}),
    Strategy("cassure", "Cassure de plus haut", "achète quand le prix casse son plus haut", cassure_plus_haut,
             {"n": [20, 55], "volume": [False, True], "sl": [2, 3], "tp": [None], "hold": [None]}),
    Strategy("rebond_rapide", "Rebond rapide", "court terme : petit rebond, objectif de gain", rebond_rapide,
             {"k": [3, 6], "chute": [0.05, 0.08], "sl": [2], "tp": [1.5, 2.5], "hold": [12]}),
    Strategy("elan_volume", "Élan + volume", "court terme : départ avec gros volume", elan_volume,
             {"hausse": [0.02, 0.03], "vol": [2, 3], "sl": [1.5], "tp": [3], "hold": [24, 48]}),
]
BY_KEY = {s.key: s for s in STRATEGIES}


def expand(p: dict) -> dict:
    """Déplie les paramètres groupés (ex. rapide_lente) avant de les passer à la stratégie."""
    p = dict(p)
    if "rapide_lente" in p:
        p["rapide"], p["lente"] = p.pop("rapide_lente")
    return p


def signals(df: pd.DataFrame, key: str, params: dict):
    entry, exit_ = BY_KEY[key].fn(df, expand(params))
    return entry.fillna(False).to_numpy(bool), exit_.fillna(False).to_numpy(bool)


def all_combos() -> list[tuple[str, str, dict]]:
    """Toutes les (stratégie, unité de temps, réglages) testées par le scanner."""
    return [(s.key, tf, c) for s in STRATEGIES for tf in TIMEFRAMES for c in s.combos()]


WARMUP = 220  # bougies ignorées au début (le temps que les indicateurs soient fiables)
