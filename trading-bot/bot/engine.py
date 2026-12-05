"""Moteur de backtest rapide : une stratégie, une crypto, une position à la fois.

Règles (identiques au bot en direct) :
- signal à la clôture d'une bougie -> achat à l'ouverture de la suivante ;
- stop de perte et objectif de gain fixés à l'achat (multiples de l'ATR) ;
  si les deux sont touchés dans la même bougie, on compte le stop (prudent) ;
- signal de vente -> vente à l'ouverture de la bougie suivante ;
- frais + glissement payés à l'achat ET à la vente.
"""
import numpy as np
import pandas as pd

from .strategies import WARMUP, atr, signals

COST = 0.0045  # par ordre : 0,4 % de frais Kraken (ordre au marché) + 0,05 % de glissement


def simulate(o, h, l, c, a, entry, exit_, sl, tp, hold, start=WARMUP, end=None, cost=COST):
    """Renvoie la liste des trades : (indice achat, indice vente, rendement net)."""
    n = len(c) if end is None else end
    trades = []
    i = start
    while i < n - 1:
        # prochain signal d'achat
        nxt = np.flatnonzero(entry[i:n - 1])
        if not len(nxt):
            break
        i += int(nxt[0])
        k = i + 1  # bougie d'achat
        price = o[k]
        stop = price - sl * a[i]
        target = price + tp * a[i] if tp else np.inf
        last = n - 1 if hold is None else min(n - 1, k + hold - 1)
        seg = slice(k, last + 1)
        hit_sl = l[seg] <= stop
        hit_tp = h[seg] >= target
        sig = exit_[seg].copy()
        sig[-1] = False  # pas de bougie suivante pour exécuter
        idx = np.flatnonzero(hit_sl | hit_tp | sig)
        if len(idx):
            j = k + int(idx[0])
            r = j - k
            if hit_sl[r]:
                out = min(o[j], stop) if j > k else stop
            elif hit_tp[r]:
                out = max(o[j], target) if j > k else target
            else:
                j += 1
                out = o[j]
        else:
            j, out = last, c[last]
        trades.append((k, j, out * (1 - cost) / (price * (1 + cost)) - 1))
        i = j
    return trades


def stats(trades, bars: int, bars_per_year: float = 0) -> dict:
    """Résumé d'une liste de trades (capital entièrement réinvesti à chaque trade)."""
    if not trades:
        return {"trades": 0, "gain_pct": 0.0, "pf": 0.0, "gagnants_pct": 0.0, "chute_max_pct": 0.0, "exposition_pct": 0.0}
    r = np.array([t[2] for t in trades])
    eq = np.cumprod(1 + r)
    dd = (eq / np.maximum.accumulate(np.r_[1.0, eq])[1:] - 1).min()
    wins, losses = r[r > 0].sum(), -r[r < 0].sum()
    held = sum(t[1] - t[0] + 1 for t in trades)
    return {
        "trades": len(r),
        "gain_pct": round(float(eq[-1] - 1) * 100, 1),
        "pf": round(float(wins / losses), 2) if losses > 0 else 99.0,
        "gagnants_pct": round(float((r > 0).mean()) * 100, 1),
        "chute_max_pct": round(float(min(dd, 0)) * 100, 1),
        "exposition_pct": round(held / max(bars, 1) * 100, 1),
    }


class Prepared:
    """Bougies d'une crypto pour une unité de temps, prêtes pour simulate()."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        self.o, self.h, self.l, self.c = (self.df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.a = atr(self.df).to_numpy(float)
        self._cache = {}

    def run(self, key, params, start=WARMUP, end=None):
        # les signaux ne dépendent pas du stop / objectif / durée : on les calcule une fois
        sig_key = (key, tuple(sorted((k, v) for k, v in params.items() if k not in ("sl", "tp", "hold"))))
        if sig_key not in self._cache:
            self._cache[sig_key] = signals(self.df, key, params)
        entry, exit_ = self._cache[sig_key]
        return simulate(self.o, self.h, self.l, self.c, self.a, entry, exit_,
                        params["sl"], params["tp"], params["hold"], start, end)
