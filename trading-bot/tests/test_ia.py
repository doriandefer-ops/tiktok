import json

import numpy as np
import pandas as pd
import pytest

from bot import ia
from bot.engine import Prepared, simulate, stats
from bot.marche import classify, whales_bearish
from bot.strategies import STRATEGIES, WARMUP, all_combos, signals


def candles(n=1500, seed=3, drift=0.0, vol=0.02):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    open_ = np.r_[close[0], close[:-1]]
    spread = np.abs(rng.normal(0, vol / 2, n)) * close
    return pd.DataFrame({"ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
                         "open": open_, "close": close,
                         "high": np.maximum(open_, close) + spread, "low": np.minimum(open_, close) - spread,
                         "volume": rng.lognormal(0, 1, n)})


@pytest.mark.parametrize("strategy", STRATEGIES, ids=lambda s: s.key)
def test_no_lookahead(strategy):
    """Le signal d'une bougie ne dépend jamais des bougies suivantes."""
    df = candles()
    for params in strategy.combos():
        e_full, x_full = signals(df, strategy.key, params)
        e_part, x_part = signals(df.iloc[:900], strategy.key, params)
        assert (e_full[:900] == e_part).all() and (x_full[:900] == x_part).all()


def test_every_strategy_trades_sometimes():
    df = candles(3000)
    p = Prepared(df)
    for s in STRATEGIES:
        assert any(p.run(s.key, c) for c in s.combos()), s.key


def test_combo_count():
    assert len(all_combos()) == 180


def arrays(n=10, price=100.0):
    o = np.full(n, price); h = o + 1; l = o - 1; c = o.copy(); a = np.full(n, 2.0)
    return o, h, l, c, a


def test_stop_loss_and_costs():
    o, h, l, c, a = arrays()
    entry = np.zeros(10, bool); entry[2] = True
    l[5] = 90  # stop à 100 - 2*2 = 96
    t = simulate(o, h, l, c, a, entry, np.zeros(10, bool), sl=2, tp=None, hold=None, start=0, cost=0.01)
    k, j, r = t[0]
    assert (k, j) == (3, 5)
    assert r == pytest.approx(96 * 0.99 / (100 * 1.01) - 1)


def test_take_profit_and_exit_signal():
    o, h, l, c, a = arrays()
    entry = np.zeros(10, bool); entry[1] = True
    h[4] = 120  # objectif 100 + 3*2 = 106
    t = simulate(o, h, l, c, a, entry, np.zeros(10, bool), sl=5, tp=3, hold=None, start=0, cost=0)
    assert t[0][1] == 4 and t[0][2] == pytest.approx(0.06)
    ex = np.zeros(10, bool); ex[3] = True
    o2 = o.copy(); o2[4] = 103
    t = simulate(o2, h * 0 + 101, l, c, a, entry, ex, sl=5, tp=None, hold=None, start=0, cost=0)
    assert t[0][1] == 4 and t[0][2] == pytest.approx(0.03)  # vendu à l'ouverture suivante


def test_max_hold():
    o, h, l, c, a = arrays(20)
    entry = np.zeros(20, bool); entry[0] = True
    t = simulate(o, h, l, c, a, entry, np.zeros(20, bool), sl=5, tp=None, hold=4, start=0, cost=0)
    assert t[0][:2] == (1, 4)


def test_stats():
    s = stats([(0, 1, 0.1), (2, 3, -0.05)], bars=10)
    assert s["trades"] == 2 and s["gain_pct"] == pytest.approx(4.5) and s["pf"] == 2.0
    assert s["chute_max_pct"] == pytest.approx(-5.0)


def test_news_classification():
    n = classify("Major exchange hacked, $200M drained", ["BTC", "ETH"])
    assert n["alerte"] and n["marche"]
    n = classify("Solana : piratage d'un protocole", ["SOL", "BTC"])
    assert n["alerte"] and n["cryptos"] == ["SOL"] and not n["marche"]
    n = classify("Trump says bitcoin reserve is coming", ["BTC"])
    assert n["trump"] and not n["alerte"]


def test_whales_bearish():
    w = {"cryptos": {"BTC": {"hausse": 2, "baisse": 10, "montant_hausse": 1e5, "montant_baisse": 9e6},
                     "ETH": {"hausse": 1, "baisse": 1, "montant_hausse": 1, "montant_baisse": 9}}}
    assert whales_bearish(w, "BTC")
    assert not whales_bearish(w, "ETH")  # pas assez de traders
    assert not whales_bearish(w, "SOL") and not whales_bearish(None, "BTC")


# ------------------------------------------------------------------ bot complet (simulé)
class FakeExchange:
    def __init__(self, df):
        self.df, self.price = df, float(df["close"].iloc[-1])

    def fetch_tickers(self, symbols):
        return {s: {"last": self.price} for s in symbols}

    def fetch_ticker(self, s):
        return {"last": self.price}

    def fetch_ohlcv(self, symbol, tf, limit=None):
        d = self.df.tail(limit or 720)
        return [[int(t.value // 10**6), o, h, l, c, v] for t, o, h, l, c, v in
                d[["ts", "open", "high", "low", "close", "volume"]].itertuples(index=False)]

    def market(self, s):
        return {"limits": {"cost": {"min": 0.5}}}


class FakeMarket:
    def __init__(self, danger=None):
        self._danger = danger

    def refresh(self):
        pass

    def danger(self):
        return self._danger

    def blocked(self, base):
        return None


def make_bot(tmp_path, monkeypatch, df, danger=None):
    monkeypatch.chdir(tmp_path)
    pick = {"symbol": "AAA/EUR", "base": "AAA", "strategy": "creux", "timeframe": "1h",
            "params": {"tendance": 100, "rsi": 101, "sl": 2, "tp": None, "hold": None}}  # rsi<101 : achète tout de suite
    (tmp_path / "selection.json").write_text(json.dumps(
        {"cryptos_scannees": 1, "strategies_par_crypto": 180, "selection": [pick]}))
    return ia.IABot(ia.IAConfig(), ex=FakeExchange(df), market=FakeMarket(danger))


def test_bot_buys_then_kill_switch(tmp_path, monkeypatch):
    df = candles(800, drift=0.002, vol=0.005)  # tendance haussière
    bot = make_bot(tmp_path, monkeypatch, df)
    bot.step()
    assert "AAA/EUR" in bot.positions
    pos = bot.positions["AAA/EUR"]
    assert pos["cout"] == pytest.approx(100 / 3, rel=1e-6)  # 1/3 du capital
    bot.ex.price *= 0.2  # krach de 80 % sur la crypto : -26 % sur le capital
    bot.positions["AAA/EUR"]["stop"] = 0  # on teste l'arrêt global, pas le stop
    bot.step()
    assert bot.state["arret_definitif"] and not bot.positions
    assert bot.state["trades"][-1]["raison"] == "arrêt d'urgence"
    n = len(bot.state["trades"])
    bot.step()  # plus rien ne se passe après l'arrêt définitif
    assert len(bot.state["trades"]) == n


def test_bot_respects_danger(tmp_path, monkeypatch):
    bot = make_bot(tmp_path, monkeypatch, candles(800, drift=0.002, vol=0.005), danger="krach")
    bot.step()
    assert not bot.positions and "ignoré" in bot.state["journal"][-1]["texte"]


def test_stop_loss_live(tmp_path, monkeypatch):
    bot = make_bot(tmp_path, monkeypatch, candles(800, drift=0.002, vol=0.005))
    bot.step()
    stop = bot.positions["AAA/EUR"]["stop"]
    bot.ex.price = stop * 0.999
    bot.step()
    assert not bot.positions and bot.state["trades"][-1]["raison"] == "stop de perte"
    assert bot.state["arret_definitif"] is None
