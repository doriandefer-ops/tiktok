# Bot de trading — suivi de tendance

Bot automatique en Python qui se connecte à ton compte via **CCXT**
(Kraken, Binance, Coinbase, Bitstamp, Bybit, OKX… plus de 100 plateformes crypto).
Configuré par défaut pour **Kraken, BTC/EUR + ETH/EUR, bougies de 4h**.

> ⚠️ Le trading comporte un risque de perte en capital. Les résultats passés ne garantissent
> pas les résultats futurs. Le bot démarre en **mode simulation** (`MODE=paper`).

## La stratégie

Pour chaque crypto (BTC et ETH par défaut), indépendamment :
- Tendance haussière (moyenne 12 jours > moyenne 26 jours) → le bot y investit sa part du capital
  (`POSITION_PCT` divisé par le nombre de cryptos : 50 % → 25 % par crypto).
- Tendance baissière → le bot revend cette crypto et garde des euros.
- Pas d'objectif de gain : on laisse courir les hausses. Beaucoup de petites pertes,
  quelques gros gains. Environ 1 trade par mois et par crypto.

Le but : capter une bonne partie des hausses et **éviter une grande partie des krachs**.

### Backtest (mars 2021 → sept. 2026, frais Kraken de 0,4 % + glissement inclus)

| Cryptos | Capital max investi | Gain bot | Gain achat simple | Pire chute bot | Pire chute achat simple |
|---|---|---|---|---|---|
| BTC | 50 % | +61 % | +50 % | −31 % | −74 % |
| **BTC + ETH (défaut)** | **50 %** | **+93 %** | +52 % | **−34 %** | −77 % |
| BTC + ETH | 100 % | +201 % | +52 % | −57 % | −77 % |

Limites connues : lors d'une forte hausse continue (ex. 2023-2024), le bot gagne **moins** que
l'achat simple, car il n'investit qu'une partie du capital et entre en retard.
BTC et ETH montent et baissent souvent ensemble : la diversification reste limitée.
Environ 1 trade sur 3 est gagnant : c'est normal pour ce type de stratégie.

## Installation (Windows)

1. Ouvre le dossier `trading-bot`, tape `cmd` dans la barre d'adresse, puis Entrée.
2. Dans le terminal :
   ```
   py -V:3.13 -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   copy .env.example .env
   ```
Ensuite, double-clique sur **`lancer-bot.bat`** pour démarrer le bot.
Pour les autres commandes : ouvre le terminal dans le dossier et tape d'abord `.venv\Scripts\activate`.

## Utilisation

| Commande | Effet |
|---|---|
| `python -m bot.backtest` | Teste la stratégie sur ~5 ans d'historique |
| `python -m bot.main` | Lance le bot (Ctrl+C pour l'arrêter) |
| `python -m bot.main --once` | Une seule vérification (test de connexion) |
| `python -m bot.main --status` | Capital, positions, historique des trades |
| `python -m bot.main --close` | Vend toutes les positions maintenant |

Créer un fichier nommé `STOP` dans le dossier arrête aussi le bot.

## Bot IA : 7 stratégies, 10 cryptos, filtres de marché

Une version plus complète, pensée pour une série TikTok « 100 € → objectif 200 € » :

1. **Le scanner** (`python -m bot.scan`, ou double-clic sur `lancer-scan.bat`)
   - prend toutes les cryptos achetables en euros sur Kraken (≈ 470, hors stablecoins) ;
   - télécharge 2 ans de bougies d'1 h pour chacune (gardées dans `data/ia/`) ;
   - teste **180 stratégies par crypto** : 7 stratégies × leurs réglages × 3 unités de temps (1h, 2h, 4h) ;
   - choisit les réglages sur les 16 premiers mois, puis les **vérifie sur les 8 derniers mois**
     (une période que le scanner n'a pas vue pendant le choix) ;
   - garde les 10 meilleures cryptos, chacune avec sa stratégie → `selection.json`.
   Premier scan : 30 à 60 min (téléchargement). Les suivants sont beaucoup plus rapides.
   `python -m bot.scan --max 40` fait un essai rapide sur les 40 cryptos les plus échangées.
2. **Le bot** (`python -m bot.ia`, ou double-clic sur `lancer-ia.bat`) surveille ces 10 cryptos.
   Toutes les minutes :
   - **sécurité** : si le capital baisse de 20 % depuis son plus haut, il vend tout et
     **s'arrête pour de bon** (`--reset` pour repartir de zéro) ;
   - **stops** : chaque achat a un stop de perte (et parfois un objectif de gain) ;
   - **signaux** : à la clôture de chaque bougie, la stratégie de la crypto dit acheter, vendre ou attendre ;
   - **filtres avant chaque achat** :
     - actus crypto (Cointelegraph, CoinDesk, Cryptoast, Journal du Coin) : 2 actus alarmantes
       (piratage, krach, faillite, interdiction, droits de douane…) en 6 h → plus d'achat.
       Les articles qui parlent de Trump sont repérés sur le tableau de bord ;
     - indice Peur & Avidité : pas d'achat en pleine euphorie (≥ 85/100) ;
     - les 30 meilleurs traders Hyperliquid du mois : pas d'achat si la plupart parient
       sur la baisse du Bitcoin, ou sur la baisse de la crypto visée ;
   - au maximum 3 cryptos détenues, le budget est partagé en 3.
3. **Le tableau de bord** `dashboard.html` s'ouvre au lancement et se met à jour toutes les 30 s :
   capital, jour X, objectif, stratégies, positions, ventes, sécurité, peur & avidité, actus,
   gros traders. Format téléphone, à filmer pour les épisodes.

| Commande | Effet |
|---|---|
| `python -m bot.scan` | Scan complet (à relancer chaque mois) |
| `python -m bot.scan --show` | Réaffiche le résultat du dernier scan |
| `python -m bot.ia` | Lance le bot IA |
| `python -m bot.ia --status` | Jour, capital, positions, trades |
| `python -m bot.ia --close` | Vend tout maintenant |
| `python -m bot.ia --reset` | Repartir de zéro (nouveau jour 0) |

Réglages dans `.env` : `BUDGET`, `OBJECTIF`, `MAX_POSITIONS`, `ARRET_PERTE_PCT`, `NB_CRYPTOS`… (voir `.env.example`).
Le bot IA utilise le même `MODE` que le bot classique : **simulation par défaut**.
En `MODE=live`, il n'utilise que `BUDGET` euros de ton compte.

**À savoir avant de le montrer ou d'y mettre de l'argent :**
- Ce n'est pas une IA qui « réfléchit » : ce sont des règles fixes, choisies par un scanner.
- Tester 180 stratégies sur des centaines de cryptos fait forcément ressortir des gagnants
  **par hasard**. La vérification sur 8 mois jamais vus en écarte beaucoup, pas tous.
  Les meilleurs résultats du scan sont souvent ceux qui déçoivent le plus ensuite.
- L'historique du scan vient des paires en dollars (USDT) de Binance ; le bot trade en euros sur Kraken.
- Sur les petites cryptos, l'écart entre prix d'achat et de vente peut coûter plus que les frais.
- Les filtres (actus, gros traders) n'ont pas été testés sur l'historique : ils réduisent
  le nombre d'achats, sans preuve qu'ils améliorent le résultat.
- Sur TikTok : présente-le comme une expérience, annonce le mode (simulation ou réel),
  et ne promets pas de gains.

## Version scalping (simulation uniquement)

Une version « scalping » (~20 trades par jour sur bougies d'1 minute) est fournie **pour
expérimenter uniquement** : elle ne peut pas passer d'ordre réel (aucune clé API utilisée).
Capital fictif et suivi séparés du vrai bot.

| Commande | Effet |
|---|---|
| `python -m bot.scalp --backtest` | Teste sur les 3 derniers mois (bougies 1 min) |
| double-clic sur `lancer-scalping.bat` | Simulation en direct avec les vrais prix |
| `python -m bot.scalp --status` | Résultat de la simulation |

Backtest BTC/EUR, juillet → septembre 2026 (1 807 trades, ~20 par jour) :

| Frais par ordre | Résultat |
|---|---|
| 0 % (impossible en vrai) | +10 % |
| 0,25 % | **−100 %** |
| 0,4 % (Kraken, ordres au marché) | **−100 %** |

Le gain moyen par trade avant frais (~0,006 %) est 100 fois plus petit que les frais d'un aller-retour.

## Passer en réel

1. Kraken → **Paramètres → API → Créer une clé**, avec uniquement : Query Funds,
   Query Open Orders & Trades, Query Closed Orders & Trades, Create & Modify Orders,
   Cancel/Close Orders. **Jamais « Withdraw Funds ».**
2. Dans `.env` : `API_KEY=`, `API_SECRET=`, puis `MODE=live`.
3. Avoir des euros sur le compte Kraken. Le bot ne vend que ce qu'il a lui-même acheté.

Le bot décide toutes les 4h, à la clôture des bougies. S'il est éteint, il ne pourra pas vendre
si la tendance se retourne : garde-le allumé, ou utilise `--close` avant une longue absence.
Ne partage jamais ton fichier `.env`.
