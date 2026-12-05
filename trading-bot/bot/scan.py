"""Scanner : teste toutes les stratégies sur toutes les cryptos et garde les meilleures.

Usage :
    python -m bot.scan               # scan complet (1re fois : ~20-40 min de téléchargement)
    python -m bot.scan --max 40      # scan rapide sur 40 cryptos (pour essayer)
    python -m bot.scan --show        # réaffiche le résultat du dernier scan

Étapes :
1. Liste des cryptos achetables en euros sur Kraken (hors stablecoins).
2. 2 ans de bougies d'1 heure pour chacune (archives publiques Binance, gardées dans data/).
3. Chaque crypto x chaque stratégie x chaque réglage x 3 unités de temps (1h, 2h, 4h).
4. Les réglages sont choisis sur les 16 premiers mois, puis VÉRIFIÉS sur les 8 derniers mois,
   que le scanner n'a jamais vus pendant le choix. Une crypto n'est gardée que si elle reste
   gagnante sur cette période : ça écarte une bonne partie des résultats dus au hasard.
5. On garde les N meilleures (10 par défaut), chacune avec sa stratégie.
   Résultat dans selection.json, utilisé par le bot (python -m bot.ia).

⚠️ Un bon résultat passé ne garantit rien pour la suite. Relance le scan chaque mois.
"""
import argparse
import io
import json
import os
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone

import pandas as pd

from .backtest import ARCHIVE, resample
from .engine import Prepared, stats
from .strategies import BY_KEY, STRATEGIES, TIMEFRAMES, WARMUP, all_combos

SELECTION_FILE = "selection.json"
DATA_DIR = os.path.join("data", "ia")
MONTHS = 24
TRAIN_SHARE = 2 / 3
STABLES = {"USDT", "USDC", "DAI", "USDE", "USDS", "USDD", "USDUC", "PYUSD", "TUSD", "FDUSD", "EURC", "EURCV",
           "EUROP", "EURQ", "EURT", "MIM", "PAXG", "TBTC", "WBTC", "JITOSOL", "MSOL", "LSSOL", "XU3O8", "RLUSD"}
BARS_PER_YEAR = {"1h": 8760, "2h": 4380, "4h": 2190}

# Critères de validation
MIN_TRADES_TRAIN = 8
MIN_TRADES_TEST = 5
MIN_PF_TRAIN = 1.1
MIN_PF_TEST = 1.2
MAX_DD_TEST = -25.0


# ------------------------------------------------------------------ données
def months_back(n: int) -> list[tuple[int, int]]:
    y, m = date.today().year, date.today().month
    out = []
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append((y, m))
    return out[::-1]


def _get(url: str) -> bytes | None:
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # réseau
            err = e
    raise RuntimeError(f"téléchargement impossible : {url} ({err})")


def load_history(base: str) -> pd.DataFrame | None:
    """2 ans de bougies 1h pour BASE/USDT (None si la crypto n'est pas dans les archives)."""
    pair = f"{base}USDT"
    os.makedirs(DATA_DIR, exist_ok=True)
    cache = os.path.join(DATA_DIR, f"{pair}.pkl.gz")
    months = months_back(MONTHS)
    tag = f"{months[-1][0]}-{months[-1][1]:02d}"
    if os.path.exists(cache):
        df = pd.read_pickle(cache)
        if df.attrs.get("tag") == tag:
            return df if len(df) else None
    frames = []
    for y, m in reversed(months):  # du plus récent au plus ancien
        raw = _get(ARCHIVE.format(s=pair, i="1h", y=y, m=m))
        if raw is None:
            if frames:
                break  # crypto pas encore cotée avant ce mois
            continue  # mois le plus récent pas encore publié
        z = zipfile.ZipFile(io.BytesIO(raw))
        frames.append(pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, usecols=range(6)))
    if frames:
        df = pd.concat(frames[::-1])
        df.columns = ["ts", "open", "high", "low", "close", "volume"]
        df = df[pd.to_numeric(df["ts"], errors="coerce").notna()].astype(float)
        df["ts"] = df["ts"].where(df["ts"] < 1e14, df["ts"] / 1000)
        df = df.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    else:
        df = pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
    df.attrs["tag"] = tag
    df.to_pickle(cache)
    return df if len(df) else None


def kraken_universe(min_volume_eur: float):
    """Cryptos en euros sur Kraken + volume échangé sur 24h."""
    import ccxt

    ex = ccxt.kraken({"enableRateLimit": True})
    ex.load_markets()
    bases = sorted({m["base"] for m in ex.markets.values()
                    if m["quote"] == "EUR" and m["spot"] and m["active"] and m["base"] not in STABLES})
    vols = {}
    try:
        for sym, t in ex.fetch_tickers([f"{b}/EUR" for b in bases]).items():
            v = t.get("quoteVolume") or ((t.get("baseVolume") or 0) * (t.get("last") or 0))
            vols[sym.split("/")[0]] = float(v or 0)
    except Exception as e:
        print(f"  (volumes Kraken indisponibles : {e})")
    return bases, vols


# ------------------------------------------------------------------ évaluation
def evaluate(base: str) -> dict | None:
    """Teste toutes les combinaisons sur une crypto. Renvoie la meilleure par stratégie."""
    df1h = load_history(base)
    if df1h is None or len(df1h) < 24 * 200:  # au moins ~200 jours d'historique
        return None
    frames = {"1h": df1h}
    for tf in ("2h", "4h"):
        frames[tf] = resample(df1h, tf)
    prepared = {tf: Prepared(f) for tf, f in frames.items()}
    best = {}
    for key, tf, params in all_combos():
        p = prepared[tf]
        n = len(p.c)
        split = int(n * TRAIN_SHARE)
        if split - WARMUP < 100:
            continue
        tr = stats(p.run(key, params, WARMUP, split), split - WARMUP, BARS_PER_YEAR[tf])
        if tr["trades"] < MIN_TRADES_TRAIN or tr["pf"] < MIN_PF_TRAIN or tr["gain_pct"] <= 0:
            continue
        years = (split - WARMUP) / BARS_PER_YEAR[tf]
        score = ((1 + tr["gain_pct"] / 100) ** (1 / years) - 1) * 100
        if key not in best or score > best[key]["score_train"]:
            best[key] = {"strategy": key, "timeframe": tf, "params": params, "train": tr,
                         "score_train": round(score, 1), "split": split}
    out = {}
    for key, b in best.items():
        p = prepared[b["timeframe"]]
        n, split = len(p.c), b.pop("split")
        te = stats(p.run(key, b["params"], split, n), n - split, BARS_PER_YEAR[b["timeframe"]])
        years = (n - split) / BARS_PER_YEAR[b["timeframe"]]
        b["test"] = te
        b["score_test"] = round(((1 + te["gain_pct"] / 100) ** (1 / years) - 1) * 100, 1) if te["gain_pct"] > -100 else -100.0
        b["valide"] = (te["trades"] >= MIN_TRADES_TEST and te["pf"] >= MIN_PF_TEST
                       and te["gain_pct"] > 0 and te["chute_max_pct"] >= MAX_DD_TEST)
        out[key] = b
    period = (str(pd.to_datetime(df1h["ts"].iloc[0], unit="ms"))[:10], str(pd.to_datetime(df1h["ts"].iloc[-1], unit="ms"))[:10])
    return {"base": base, "periode": period, "strategies": out}


# ------------------------------------------------------------------ scan
def scan(max_cryptos: int | None, keep: int, min_volume_eur: float, workers: int):
    print("Liste des cryptos en euros sur Kraken…")
    bases, vols = kraken_universe(min_volume_eur)
    if max_cryptos:
        # scan rapide : les plus échangées d'abord
        bases = sorted(bases, key=lambda b: -vols.get(b, 0))[:max_cryptos]
    print(f"  {len(bases)} cryptos. Téléchargement de 2 ans d'historique (gardé dans {DATA_DIR})…")
    have = []
    with ThreadPoolExecutor(6) as pool:
        futs = {pool.submit(load_history, b): b for b in bases}
        for i, f in enumerate(as_completed(futs), 1):
            b = futs[f]
            try:
                if f.result() is not None:
                    have.append(b)
            except Exception as e:
                print(f"  {b} : {e}")
            if i % 25 == 0 or i == len(bases):
                print(f"  {i}/{len(bases)} cryptos vérifiées ({len(have)} avec historique)")
    n_combos = len(all_combos())
    print(f"\nTest de {n_combos} stratégies par crypto sur {len(have)} cryptos "
          f"({n_combos * len(have):,} backtests)…".replace(",", " "))
    results = []
    with ProcessPoolExecutor(workers) as pool:
        futs = {pool.submit(evaluate, b): b for b in have}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                r = f.result()
            except Exception as e:
                print(f"  {futs[f]} : erreur {e}")
                continue
            if r:
                results.append(r)
            if i % 20 == 0 or i == len(have):
                print(f"  {i}/{len(have)} cryptos testées")
    return select(results, len(bases), n_combos, keep, vols, min_volume_eur)


def select(results, scanned, n_combos, keep, vols, min_volume_eur) -> dict:
    candidates, too_small = [], 0
    for r in results:
        valid = [s for s in r["strategies"].values() if s["valide"]]
        if not valid:
            continue
        if vols and vols.get(r["base"], 0) < min_volume_eur:
            too_small += 1
            continue
        b = max(valid, key=lambda s: s["score_train"])  # le test ne sert qu'à valider, pas à choisir
        candidates.append({"symbol": f"{r['base']}/EUR", "base": r["base"], "periode": r["periode"],
                           "volume_24h_eur": round(vols.get(r["base"], 0)),
                           "robustesse": min(b["score_train"], b["score_test"]), **b})
    candidates.sort(key=lambda c: -c["robustesse"])
    chosen = candidates[:keep]
    per_strategy = {s.key: sum(c["strategy"] == s.key for c in chosen) for s in STRATEGIES}
    sel = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cryptos_scannees": scanned,
        "cryptos_testees": len(results),
        "strategies_par_crypto": n_combos,
        "validees": len(candidates),
        "ecartees_volume": too_small,
        "par_strategie": per_strategy,
        "selection": chosen,
    }
    with open(SELECTION_FILE, "w", encoding="utf-8") as f:
        json.dump(sel, f, indent=2, ensure_ascii=False)
    return sel


def show(sel: dict):
    print(f"\n=== Résultat du scan ({sel['date'][:16].replace('T', ' ')}) ===")
    print(f"Cryptos scannées : {sel['cryptos_scannees']} (dont {sel['cryptos_testees']} avec assez d'historique)")
    print(f"Stratégies testées par crypto : {sel['strategies_par_crypto']} (7 stratégies x réglages x 1h/2h/4h)")
    print(f"Validées sur une période jamais vue : {sel['validees']}"
          + (f" (+{sel['ecartees_volume']} écartées : pas assez échangées sur Kraken)" if sel["ecartees_volume"] else ""))
    print(f"\n{sel['cryptos_scannees']} -> {len(sel['selection'])} gardées\n")
    print(f"{'Crypto':10} {'Stratégie':24} {'TF':3}  {'16 mois (choix)':>22}  {'8 mois (jamais vus)':>24}")
    for c in sel["selection"]:
        tr, te = c["train"], c["test"]
        print(f"{c['symbol']:10} {BY_KEY[c['strategy']].name:24} {c['timeframe']:3}  "
              f"{tr['gain_pct']:+8.1f} % {tr['trades']:4} trades  "
              f"{te['gain_pct']:+8.1f} % {te['trades']:3} tr. PF {te['pf']:.2f}")
    print("\nPar stratégie :")
    for s in STRATEGIES:
        n = sel["par_strategie"].get(s.key, 0)
        print(f"  {s.name:26} {n} crypto(s)" if n else f"  {s.name:26} aucune crypto validée")
    print("\nRésultats PASSÉS, frais Kraken inclus (0,45 % par ordre). Aucune garantie pour la suite.")


def main():
    p = argparse.ArgumentParser(description="Scanner de cryptos et stratégies")
    p.add_argument("--max", type=int, help="limiter aux N cryptos les plus échangées (scan rapide)")
    p.add_argument("--keep", type=int, default=int(os.getenv("NB_CRYPTOS", 10)), help="nombre de cryptos gardées")
    p.add_argument("--min-volume", type=float, default=100_000, help="volume Kraken 24h minimum en euros")
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    p.add_argument("--show", action="store_true", help="réafficher le dernier résultat")
    args = p.parse_args()
    if args.show:
        with open(SELECTION_FILE, encoding="utf-8") as f:
            show(json.load(f))
        return
    show(scan(args.max, args.keep, args.min_volume, args.workers))


if __name__ == "__main__":
    main()
