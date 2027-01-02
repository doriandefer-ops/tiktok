# Production

## Outils constatés (conteneur cloud, 4 cœurs, 15 Go de RAM, sans GPU)
| Besoin | Présent | À ajouter |
|---|---|---|
| Images | ImageMagick, Pillow, Chromium (rendu SVG/canvas) | Krita, et une tablette ou un dessinateur ; modèle génératif sur machine à GPU |
| Animation 2D | Rendu image par image en code | Blender (Grease Pencil) ou OpenToonz |
| Interpolation | Filtre `minterpolate` de ffmpeg, à éviter sur le dessin au trait | RIFE, avec GPU, pour les seuls mouvements lents |
| Voix françaises | Aucune installée. Le dépôt utilise déjà `edge-tts` et `kokoro-onnx` | Comédiens pour la version finale ; synthèse pour les maquettes |
| Synchronisation labiale | Aucun outil | Rhubarb Lip Sync (mode phonétique), retouche manuelle |
| Montage et export | ffmpeg | DaVinci Resolve pour l'étalonnage |
| Musique | Synthèse en Python (`destins-oublies/musique.py`) | FluidSynth et banques orchestrales, ou compositeur |

Aucun ordinateur personnel n'est relié à la session : cet audit ne dit rien de votre propre machine.

## Faisabilité
- 24 × 22 min × 24 i/s = **760 320 images**, soit environ **380 000 dessins** par deux.
- Ce volume, au niveau d'une grande série télévisée, demande une équipe de studio. Il n'est **pas
  atteignable** avec ce conteneur, ni avec l'IA seule aujourd'hui.
- Réaliste ici : scénarios, storyboards, animatiques sonorisées et une séquence courte au style graphique
  volontairement simple.
- Avec un GPU et un dessinateur : viser un pilote, puis un épisode, avant toute promesse de saison.

## Étapes et validations
1. **Préproduction** (ici) → validation de l'univers et du découpage.
2. **Animatique de la séquence pilote** → validation du rythme.
3. **Un plan test fini** (plan 13, l'impact) → validation du style.
4. **Séquence pilote complète** → décision : continuer, changer d'outils ou s'entourer.
5. Scénario complet de l'épisode 1, puis production plan par plan.

## Nommage
`plans/eEE_sSS_pPPP_vVV.mp4`, par exemple `e01_s01_p013_v02.mp4`. Une version validée n'est jamais écrasée.

## Contrôle qualité d'un plan
- [ ] Le fichier s'ouvre : 1920×1080, 24 i/s, durée conforme au storyboard
- [ ] Proportions et couleurs conformes à la planche
- [ ] Aucun personnage qui glisse : appuis et poids lisibles
- [ ] Raccord avec les plans voisins (position, regard, lumière)
- [ ] L'onde respecte les trois règles de combat
- [ ] Lèvres calées à deux images près, dialogue intelligible
- [ ] Musique, voix et images originales ou autorisées, source notée
