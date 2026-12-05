"""Tableau de bord du bot IA : dashboard.html, mis à jour chaque minute.

Ouvre-le dans ton navigateur (double-clic) : il se rafraîchit tout seul.
Format téléphone (vertical), pensé pour être filmé ou capturé pour TikTok.
"""
import html
import os
from datetime import datetime, timezone

from .strategies import BY_KEY, STRATEGIES

OUT = "dashboard.html"
COLORS = {"calme": "#ff4d8d", "tendance": "#f5a524", "bande_basse": "#22d3a6", "creux": "#a855f7",
          "cassure": "#3b82f6", "rebond_rapide": "#eab308", "elan_volume": "#f97316"}


def e(x) -> str:
    return html.escape(str(x))


def euro(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def ago(iso: str) -> str:
    d = datetime.now(timezone.utc) - datetime.fromisoformat(iso)
    m = int(d.total_seconds() // 60)
    return f"il y a {m} min" if m < 60 else f"il y a {m // 60} h" if m < 1440 else f"il y a {m // 1440} j"


def gauge(v: int) -> str:
    """Jauge demi-cercle Peur & Avidité (0-100)."""
    import math
    a = math.pi * (1 - v / 100)
    x, y = 100 + 70 * math.cos(a), 95 - 70 * math.sin(a)
    return (f'<svg viewBox="0 0 200 110" width="180"><defs><linearGradient id="g">'
            f'<stop offset="0" stop-color="#ef4444"/><stop offset=".5" stop-color="#eab308"/>'
            f'<stop offset="1" stop-color="#22c55e"/></linearGradient></defs>'
            f'<path d="M20 95 A80 80 0 0 1 180 95" fill="none" stroke="url(#g)" stroke-width="16" stroke-linecap="round"/>'
            f'<line x1="100" y1="95" x2="{x:.1f}" y2="{y:.1f}" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
            f'<circle cx="100" cy="95" r="7" fill="#fff"/></svg>')


def write_dashboard(bot, path: str = OUT):
    st, cfg = bot.state, bot.cfg
    prices = st.get("prix", {})
    eq = bot.equity(prices)
    gain = eq - cfg.budget
    progress = max(0.0, min(1.0, (eq - cfg.budget) / max(cfg.objectif - cfg.budget, 1e-9)))
    peak = st["plus_haut"]
    below = max(0.0, (1 - eq / peak) * 100) if peak else 0
    trades = st["trades"]
    stopped = st.get("arret_definitif")
    m = st.get("marche", {})

    # positions
    pos_html = ""
    for s, p in bot.positions.items():
        v = p["qty"] * prices.get(s, p["entry"])
        d = v - p["cout"]
        pos_html += (f'<div class="row"><div><b>{e(s.split("/")[0])}</b><small>{e(BY_KEY[p["strategie"]].name)}'
                     f' · {e(ago(p["ouvert_le"]))}</small></div><div class="r"><b>{euro(v)}</b>'
                     f'<small class="{"up" if d >= 0 else "down"}">{d:+.2f} €</small></div></div>')
    if not pos_html:
        pos_html = '<p class="muted">Aucune pour l\'instant. Le bot achète dès qu\'une stratégie donne un signal.</p>'

    # stratégies
    strat_html = ""
    for s in STRATEGIES:
        picks = [c for c in bot.picks.values() if c["strategy"] == s.key]
        held = [x for x, p in bot.positions.items() if p["strategie"] == s.key]
        tfs = sorted({c["timeframe"] for c in picks}, key=lambda t: int(t[:-1]))
        state = (f"en position : {', '.join(x.split('/')[0] for x in held)}" if held
                 else "en attente d'un signal" if picks else "aucune crypto validée")
        sells = sum(t["strategie"] == s.key for t in trades)
        strat_html += (f'<div class="strat {"off" if not picks else ""}" style="--c:{COLORS[s.key]}">'
                       f'<div class="dot"></div><div class="grow"><b>{e(s.name)}</b><small>{e(state)}</small>'
                       f'<small>{len(picks)} crypto{"s" if len(picks) > 1 else ""}'
                       f'{": " + e(", ".join(c["base"] for c in picks)) if picks else ""}</small></div>'
                       f'<div class="r">{"".join(f"<span class=tag>{t.upper()}</span>" for t in tfs)}'
                       f'<small>{sells or "aucune"} vente{"s" if sells > 1 else ""}</small></div></div>')

    # ventes
    sales = "".join(
        f'<div class="row"><div><b>{e(t["symbol"].split("/")[0])}</b><small>{e(t["raison"])} · {e(ago(t["ferme_le"]))}</small></div>'
        f'<div class="r {"up" if t["resultat"] >= 0 else "down"}"><b>{t["resultat"]:+.2f} €</b>'
        f'<small>{t["resultat_pct"]:+.1f} %</small></div></div>' for t in reversed(trades[-8:])
    ) or '<p class="muted">Pas encore de vente.</p>'

    # actus
    news = m.get("actus", [])[:8]
    news_html = "".join(
        f'<div class="news {"alert" if n["alerte"] else ""}"><small>{e(n["source"])} · {e(ago(n["date"]))}'
        f'{" · <span class=tag>TRUMP</span>" if n["trump"] else ""}{" · <span class=tag-r>ALERTE</span>" if n["alerte"] else ""}'
        f'</small><div>{e(n["titre"])}</div></div>' for n in news
    ) or '<p class="muted">Actus pas encore chargées.</p>'

    # peur & avidité
    fg = m.get("peur")
    fg_html = (f'<div class="center">{gauge(fg["valeur"])}<div class="big {"down" if fg["valeur"] < 45 else "up" if fg["valeur"] > 55 else ""}">'
               f'{fg["valeur"]}/100</div><span class="pill">{e(fg["texte"].upper())}</span></div>') if fg else '<p class="muted">—</p>'

    # gros traders
    w = m.get("baleines")
    whales_html = ""
    if w:
        coins = dict.fromkeys(["BTC", "ETH", "SOL", "HYPE"] + [c["base"] for c in bot.picks.values()])
        for coin in coins:
            c = w["cryptos"].get(coin)
            if not c:
                continue
            tot = c["montant_hausse"] + c["montant_baisse"]
            up = c["montant_hausse"] / tot * 100 if tot else 50
            whales_html += (f'<div class="whale" data-c="{e(coin)}"><div class="row"><b>{e(coin)}</b>'
                            f'<small>{c["hausse"]} à la hausse · {c["baisse"]} à la baisse · {tot / 1e6:,.1f} M$</small></div>'
                            f'<div class="bar"><i style="width:{up:.0f}%"></i></div></div>')
        whales_html = (f'<p class="muted">Positions des {w["traders"]} meilleurs traders Hyperliquid du mois · '
                       f'{e(ago(w["date"]))}. Vert : à la hausse, rouge : à la baisse.</p>' + whales_html)
    else:
        whales_html = '<p class="muted">Pas encore chargé (mis à jour toutes les 4 h).</p>'

    journal = "".join(f'<div class="log"><small>{e(j["date"][11:16])}</small> {e(j["texte"])}</div>'
                      for j in reversed(st["journal"][-10:])) or '<p class="muted">Rien pour l\'instant.</p>'
    danger = st.get("danger")
    status = ('<span class="pill red">ARRÊT TOTAL</span>' if stopped else
              '<span class="pill red">⏸ ACHATS EN PAUSE</span>' if danger else
              '<span class="pill green">● EN MARCHE</span>')
    sel = bot.sel

    page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="30"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jour {bot.day()} · {euro(eq)}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#07090d;color:#e8edf3;font:15px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
.app{{max-width:430px;margin:0 auto;padding:18px 14px 40px}}
.top{{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#8b95a5;letter-spacing:.06em}}
.card{{background:#11151c;border:1px solid #1d2430;border-radius:18px;padding:16px;margin-top:14px}}
.hero{{background:linear-gradient(135deg,#ff5f3d,#ff2d55 60%,#c026d3);border:0;color:#fff}}
.hero .big{{font-size:44px;font-weight:800;letter-spacing:-.02em}}
h2{{font-size:13px;color:#8b95a5;text-transform:uppercase;letter-spacing:.08em;margin:0 0 10px}}
small{{display:block;color:#8b95a5;font-size:12px}}.hero small{{color:#ffe4e6}}
.row{{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 0}}
.r{{text-align:right}}.up{{color:#22c55e}}.down{{color:#ef4444}}.muted{{color:#8b95a5;font-size:13px;margin:4px 0}}
.prog{{height:10px;border-radius:9px;background:#ffffff33;margin:12px 0 6px;overflow:hidden}}.prog i{{display:block;height:100%;background:#fff}}
.strat{{display:flex;gap:10px;align-items:center;border:1px solid #1d2430;border-left:3px solid var(--c);border-radius:14px;padding:10px;margin:8px 0}}
.strat.off{{opacity:.38}}.dot{{width:30px;height:30px;border-radius:50%;background:var(--c);flex:none;box-shadow:0 0 18px var(--c)}}
.grow{{flex:1}}.tag{{display:inline-block;font-size:10px;background:#1d2430;border-radius:6px;padding:2px 6px;margin-left:3px;color:#cbd5e1}}
.tag-r{{display:inline-block;font-size:10px;background:#7f1d1d;color:#fecaca;border-radius:6px;padding:1px 6px}}
.pill{{display:inline-block;font-size:11px;font-weight:700;border-radius:99px;padding:3px 10px;background:#1d2430}}
.pill.green{{background:#14532d;color:#86efac}}.pill.red{{background:#7f1d1d;color:#fecaca}}
.center{{text-align:center}}.big{{font-size:30px;font-weight:800}}
.news{{padding:8px 0;border-bottom:1px solid #1d2430}}.news.alert div{{color:#fca5a5}}
.bar{{height:6px;border-radius:6px;background:#ef4444;overflow:hidden;margin-bottom:6px}}.bar i{{display:block;height:100%;background:#22c55e}}
.sec{{height:8px;border-radius:8px;background:#1d2430;overflow:hidden;margin-top:8px}}.sec i{{display:block;height:100%;background:linear-gradient(90deg,#eab308,#ef4444)}}
.log{{font-size:13px;padding:5px 0;border-bottom:1px solid #1d2430}}.log small{{display:inline;color:#22c55e}}
.stats{{display:flex;gap:8px}}.stats div{{flex:1;background:#0b0e13;border-radius:12px;padding:10px;text-align:center}}.stats b{{font-size:20px;display:block}}
</style></head><body><div class="app">
<div class="top"><span>JOUR {bot.day()} · {euro(eq)}</span>{status}</div>
<div class="card hero"><small>Bot IA · {"simulation" if not cfg.live else "argent réel"}</small>
<div class="big">{euro(eq)}</div>
<small>{gain:+.2f} € ({gain / cfg.budget * 100:+.1f} %) depuis le jour 0 · départ {euro(cfg.budget)}</small>
<div class="prog"><i style="width:{progress * 100:.1f}%"></i></div><small>Objectif : {euro(cfg.objectif)}</small></div>
{f'<div class="card" style="border-color:#7f1d1d"><h2 class="down">Danger : le bot n\'achète plus</h2>{e(danger)}</div>' if danger and not stopped else ""}
{f'<div class="card" style="border-color:#7f1d1d"><h2 class="down">Arrêt total</h2>Perte de {cfg.arret_pct:g} % atteinte le {e(stopped["date"][:10])} : tout a été vendu, le bot s\'est arrêté pour de bon.</div>' if stopped else ""}
<div class="card"><div class="stats"><div><b>{sel["cryptos_scannees"]}</b><small>cryptos scannées</small></div>
<div><b>{sel["strategies_par_crypto"]}</b><small>stratégies testées</small></div>
<div><b>{len(bot.picks)}</b><small>cryptos gardées</small></div></div></div>
<div class="card"><h2>Cryptos détenues {len(bot.positions)}/{cfg.max_positions}</h2>{pos_html}</div>
<div class="card"><h2>{len(STRATEGIES)} stratégies · {len(bot.picks)} cryptos surveillées</h2>{strat_html}</div>
<div class="card"><h2>Ventes {len(trades)}</h2>{sales}</div>
<div class="card"><h2>Sécurité</h2><div class="row"><span>{below:.1f} % sous le plus haut</span><b class="down">arrêt à {cfg.arret_pct:g} %</b></div>
<div class="sec"><i style="width:{min(100, below / cfg.arret_pct * 100):.0f}%"></i></div>
<small style="margin-top:6px">Plus haut : {euro(peak)} · arrêt total si le capital passe sous {euro(peak * (1 - cfg.arret_pct / 100))}</small></div>
<div class="card"><h2>État du marché · Peur &amp; Avidité</h2>{fg_html}</div>
<div class="card"><h2>Actus crypto</h2>{news_html}</div>
<div class="card"><h2>Gros traders</h2>{whales_html}</div>
<div class="card"><h2>Journal du bot</h2>{journal}</div>
<p class="muted center">Mis à jour {datetime.now().strftime("%d/%m %H:%M")} · se rafraîchit toutes les 30 s</p>
</div></body></html>"""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(page)
    os.replace(tmp, path)
