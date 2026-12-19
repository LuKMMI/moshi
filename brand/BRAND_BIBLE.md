# THE JESTER ARCHIVE — Bible de marque & de production

Tout ce qui doit rester **identique d'une vidéo à l'autre**. Règles du propriétaire : `brand/MASTER_PROMPT.md`.

---

## 1. Le Jester (référence définitive, figée le 18/12/2026)

| Fichier | Usage |
|---|---|
| `brand/jester/jester_master_front.png` | **Référence maîtresse** (face, 1792×2400) |
| `brand/jester/jester_sheet.png` | Planche 5 vues (face, 3/4 gauche, profil, 3/4 contre-plongée, détail gravure) |
| `brand/jester/outro_end_a.png` | Plan final de l'outro (9:16) |
| `brand/jester/card_a.png` | Carte Joker officielle (9:16) |
| `brand/jester/candidates/` | Pistes écartées, non versionnées (v1 = cornes de diable, refusée ; historique Higgsfield) |

**Higgsfield** : Element `THE JESTER (masque officiel)`, id `29fc9dff-92b7-4f85-abda-27de97ed1d17`.
Pour un plan contenant le Jester : mettre `<<<29fc9dff-92b7-4f85-abda-27de97ed1d17>>>` dans le prompt
(modèles compatibles : nano_banana_pro, nano_banana_2, gpt_image_2, seedream, cinematic_studio…), ou passer le job
`2edd5919-a65a-4e18-a324-4d92518a0b33` en `image_references`.

**Description canonique** (à recopier, ne jamais paraphraser) :
> Sculpted Venetian-style full-face mask of a royal court jester, perfectly symmetrical, ageless; dark smoked chrome and
> mirror-polished silver; exactly two long curved jester-cap points rising from the brow and dropping outward, each ending
> in a small polished silver sphere; aged-gold harlequin lines framing the face and outlining the eyes; delicate baroque
> filigree and tiny playing-card suit engravings (spade, heart, diamond, club); pitch-black empty eye openings; softly
> closed lips with an unreadable expression. Floating in darkness, chiaroscuro.

Interdits : nez rouge, sourire, grelots, tissu, corps, yeux lumineux, cornes, maquillage de clown.
Rôle : discret pendant la narration (au plus un clin d'œil visuel), **signature finale** via l'outro.

## 2. Outro officielle — NE PAS RÉGÉNÉRER
`brand/outro/outro_master.mp4` · 4,3 s · 1080×1920 · 30 i/s · son intégré.
Minutage : carte (0–2,0 s, pivote jusqu'à la tranche) → éclair métallique + impact (2,0 s) → la lumière révèle le Jester →
« THE JESTER ARCHIVE » (Cinzel, ivoire, filets or, 2,85 s) → **coupure nette au noir à 4,0 s** → 0,3 s de noir.
Reconstruction (si besoin) : `python3 tools/jester/build_outro.py` (sources dans `brand/outro/src/`).

## 3. Palette & étalonnage
Noir #050505 · Charbon #111111 · Ivoire #E8E2D6 · Argent #BFC2C5 · Or vieilli #A88A55.
Étalonnage automatique (`tools/jester/common.py` : GRADE) : noirs relevés à #050505, hautes lumières ivoire, saturation −15 %,
vignettage, grain 35 mm léger, poussières flottantes (`brand/fx/dust_loop.mp4`, fondu « screen » ivoire).

## 4. Typographie (toutes OFL, dans `brand/fonts/`)
| Rôle | Police |
|---|---|
| Sous-titres, étiquettes | **Inter SemiBold** (sans-serif moderne) |
| Grands chiffres / cartes de révélation | **Cormorant Garamond** Bold (serif éditoriale) |
| Accroche italique (kicker) | Cormorant Garamond Medium Italic |
| Logotype, n° de dossier | **Cinzel** (capitales gravées) |

Sous-titres : Inter SemiBold 72 px, ivoire, halo noir doux ; mots-clés en or vieilli ; centrés vers 69 % de la hauteur
(dans la zone de sécurité TikTok/Reels/Shorts : rien d'essentiel au-dessus de 200 px ni sous 1 470 px ; marge droite 130 px).
Découpage : 4 mots / 24 caractères maximum, coupure sur la ponctuation, jamais un petit mot isolé en fin de bloc.

## 5. Règle archives / reconstitutions (obligatoire)
Chaque scène porte une étiquette en haut à gauche :
- `RECONSTITUTION` pour toute image ou vidéo générée par IA ;
- `ARCHIVE · <année> · <source>` pour un vrai document (photo d'époque, page de publication…), avec licence vérifiée
  (domaine public ou licence libre, Wikimedia Commons en priorité), crédit dans la description ;
- `ILLUSTRATION · <source>` pour une vraie image ou un vrai film libre de droits qui ne montre pas l'événement lui-même
  (film d'époque Prelinger, photo libre actuelle…), crédit dans la description.

## 6. Voix off
- Moteur : **ElevenLabs en direct** (compte du propriétaire, pas Higgsfield), stability 0,5. Confirmation du propriétaire
  avant chaque génération payante. Les identifiants ci-dessous sont ceux des voix testées via Higgsfield (19/12/2026) :
  retrouver la voix équivalente sur ElevenLabs.
- **Narrateur par défaut : Gideon** (`1ad38ba4-9cc4-4f2f-9fde-b0fefdf67ae5`, F0 médiane ≈ 95 Hz, la plus grave testée).
  Alternatives graves : Harrison `573e5163-59b3-4926-aab1-951ef2985f81` (106 Hz), Sterling
  `dc382508-c8bd-443c-8cb2-46e57b8d2e6f` (109 Hz), Andre `f1e8226e-2248-4d5f-b43c-0a79e9949dbf` (111 Hz).
  Écoute comparative : `brand/voice_tests/comparatif_voix_1-gideon_2-harrison_3-sterling_4-andre.mp3`.
- Une génération **par phrase** (ligne) : permet de régler chaque pause au centième et de caler les sous-titres.
  Écriture pour l'oreille : phrases courtes, chiffres écrits en toutes lettres si l'intonation l'exige, « ... » pour un silence.
- Coût ≈ 2 crédits / 400 caractères.

## 7. Identité sonore (100 % synthétisée, droits détenus)
`python3 tools/jester/sfx.py brand/sound` (graine fixe : le son ne change jamais).
- `jester_signature.wav` : flick de carte → souffle → miroitement → impact sub + accord métallique en triton (Ré–Sol♯) →
  respiration sous le titre → coupure. Calé sur l'outro.
- Kit : `sfx_impact`, `sfx_metal_hit`, `sfx_whoosh`, `sfx_riser`, `sfx_reverse_swell`, `sfx_card_flick`, `sfx_paper`.
- Musique : une partition par épisode, ElevenLabs Music v2.5 (instrumental, dark ambient, ≈ 13 crédits / 90 s),
  mixée −19 dB sous la voix avec ducking automatique. Mix final −14 LUFS, true peak −1,5 dB.

## 8. Génération d'images (prompts)
Modèle : `nano_banana_pro` 2k, 9:16 (≈ 2 crédits). Suffixe de style à ajouter à chaque prompt de reconstitution :
> cinematic vertical film still, chiaroscuro lighting, deep blacks, directional hard light, subtle volumetric haze and
> floating dust, muted palette of black, ivory, silver and aged gold, 35mm film grain, shallow depth of field,
> photorealistic, period-accurate details, no text, no watermark

Jamais deux images identiques ; un plan = une idée de l'histoire. Personnes réelles : pas de visage « reconstitué » présenté
comme fidèle ; préférer silhouettes, mains, objets, lieux, ou la vraie photo d'archive.

## 9. Animation
Image → vidéo : **Kling 4.5** (`kling_4_5_preview`, `start_image`, 1080p, 5 s ≈ 12,5 crédits ; 10 s ≈ 25).
Mouvements lents (push-in, travelling, parallaxe, fumée, lumière). Les autres plans : Ken Burns sub-pixel du moteur
(`motion` : push_in, pull_out, pan_up/down/left/right, drift, static) — gratuit. Cible : 5–8 plans animés par épisode.

## 10. Budget indicatif par épisode (≈ 75 s)
12–16 images (≈ 30) + 6–8 plans Kling (≈ 75–100) + voix (≈ 8) + musique (≈ 13) ≈ **130–150 crédits**.

## 11. Montage
`python3 tools/jester/build_video.py productions/<slug>` → `productions/<slug>/out/final.mp4` (+ .srt, .ass, planche contact).
Transitions : fondu (0,45 s) par défaut, fondu au noir pour les bascules de chapitre, cut sec pour les chocs.
Ouverture : bandeau « DOSSIER N°xxx » + accroche italique les 3 premières secondes.
