# DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son

**Statut :** ÉBAUCHE. Rien n'a été généré avec des crédits. L'animatique gratuite (`out/animatique_preview.mp4` ; la version pleine qualité `out/final.mp4` n'est pas versionnée) sert à caler les durées : voix temporaire Piper. Depuis le 19/12/2026, les images sont des archives et des films libres de droits (`research.md` § 4) ; il ne reste qu'un carton « À INTÉGRER » (S07).

- Durée visée : 70–80 s, plus 3 s d'outro.
- Chaque fait renvoie à `research.md` (colonne Faits : F1…F24).

## 1. Voix off (FR) : une ligne = une génération TTS

| Ligne | Texte | Faits |
|---|---|---|
| L01 | Quatre cent cinquante volts. Combien d'hommes ordinaires iraient jusque-là… sur un simple ordre ? | F9 |
| L02 | Des étudiants de Yale ont répondu : trois sur cent, au maximum. | F14 |
| L03 | Ils se trompaient. | F16 |
| L04 | Yale, 1961. | F1 |
| L05 | Quelques mois plus tôt s'ouvrait le procès d'Adolf Eichmann. | F3 |
| L05b | Une question : peut-on commettre l'horreur… simplement en obéissant ? | F3 |
| L06 | Le psychologue Stanley Milgram veut savoir. | F3, F24 |
| L07 | Il recrute quarante hommes ordinaires, pour une prétendue étude sur la mémoire. | F4, F5 |
| L08 | Chacun devient « professeur ». À côté, un « élève » est attaché à une chaise électrique. | F7, 1963 (« strapped into an electric chair apparatus ») |
| L09 | À chaque erreur : une décharge. Toujours plus forte. | F11 |
| L10 | Trente manettes. Les deux dernières : X, X, X. | F9 |
| L11 | À trois cents volts, l'élève frappe contre le mur. Encore, après trois cent quinze. Puis… plus rien. | F12 |
| L12 | Les hommes tremblent, transpirent. Ils se tournent vers l'homme en blouse grise. | F17, F8, 1963 (« turn to the experimenter for guidance ») |
| L13 | « L'expérience exige que vous continuiez. » « Vous n'avez pas le choix. » | F13 (traduit ; la 2ᵉ est le début de la 4ᵉ injonction) |
| L14 | Aucun ne s'arrête avant trois cents volts. | F15 |
| L15 | Vingt-six sur quarante vont jusqu'au bout. Soixante-cinq pour cent. | F16 |
| L16 | L'élève était un complice. Il ne recevait aucun choc. Mais eux… l'ignoraient. | F7 |
| L17 | Contestée, elle a été reproduite en 2009, jusqu'à cent cinquante volts : mêmes résultats, ou presque. | F21, F22, F23 |
| L18 | Et vous… à combien de volts vous seriez-vous arrêté ? | — |

**Longueur :** 198 mots, 1233 caractères. Durée mesurée avec la voix temporaire : voir le § 7.

**Choix d'écriture :**
- Les chiffres sont écrits en toutes lettres pour l'intonation.
- Les « … » marquent les silences.
- L13 traduit deux des quatre « prods » de Milgram : la 2ᵉ en entier, et le début de la 4ᵉ (« You have no other choice, you must go on »). L'original anglais apparaît à l'écran (carton S12).

## 2. Storyboard

Codes des étiquettes :
- **A** = `ARCHIVE` : vrai document de l'événement ou de la personne ;
- **I** = `ILLUSTRATION` : vraies images d'époque, libres, qui ne montrent pas l'expérience ;
- **P** = `PHOTO RÉCENTE` ;
- **R** = `RECONSTITUTION` (image IA) : aucune pour l'instant.

Les films sont recadrés en 9:16 sans rien couper (image entière sur fond flou), avec une légère poussée du moteur. Les photos ont un Ken Burns. Coût : zéro crédit.

| Scène | Ligne(s) | Visuel | Étiquette | Carton | SFX |
|---|---|---|---|---|---|
| S01 | L01 | Pupitre de voyants du système SAGE (*On Guard!*, IBM, 1956) | I · 1956 · Prelinger | **450 V** | bourdonnement électrique, clic de relais |
| S02 | L02 | Des élèves écrivent un examen (*Cheating*, 1952) | I · 1952 · Prelinger | **0 à 3 %**, « prévu par des étudiants de Yale » | crayon, papier |
| S03 | L03 | Noir | — | — | impact (cut sec) |
| S04 | L04 | Flèches du Linsly-Chittenden Hall (lieu de l'expérience, au sous-sol) | P · CC BY-SA flyoverstate | **1961**, « UNIVERSITÉ YALE » | whoosh |
| S05a | L05 | Eichmann dans sa cabine de verre, procès, 13/04/1961 | A · 1961 · Universal Newsreel | — | — |
| S05b | L05b | Eichmann debout, pendant la lecture de l'acte d'accusation | A · 1961 · Universal Newsreel | — | souffle inversé |
| S06 | L06 | Portrait de Stanley Milgram (1954) | A · 1954 · domaine public | — | flick de carte |
| S07 | L07 | Annonce de recrutement (journal de New Haven) : **à télécharger** (Wikimedia bloquait le serveur) | A · 1961 · domaine public | **40**, « hommes de 20 à 50 ans » | papier journal |
| S08 | L08 | Un homme assis, capteurs sanglés, face à un examinateur (polygraphe, US Army, 1966) | I · 1966 · US Army | — | cuir qui se tend, boucle métallique |
| S09 | L09 | Une main tourne un bouton du pupitre SAGE | I · 1956 · Prelinger | — | clic + bourdonnement |
| S10 | L10 | Gros plan sur l'appareil (polygraphe, US Army, 1966), à la place de la photo du générateur | I · 1966 · US Army | **15 – 450 V**, « 30 manettes » | 3 clics de relais successifs |
| S11 | L11 | Mur de briques peintes dans le noir, une lampe ; l'image tremble à chaque coup (`make_wall.py`) | I · texture Poly Haven (CC0) | — | 3 coups sourds dans le mur, puis 2, puis silence (la musique se coupe) |
| S12 | L12–L13 | Un homme de dos à une table de laboratoire (*Understand Your Emotions*, 1950) | I · 1950 · Prelinger | « *The experiment requires that you continue.* » (original) | néon qui grésille |
| S13 | L14 | Gros plan sur le visage d'un soldat (US Army, 1966) | I · 1966 · US Army | **0**, « arrêt avant 300 volts » | — |
| S14 | L15 | Une main vers un interrupteur du pupitre SAGE | I · 1956 · Prelinger | **65 %**, « sont allés jusqu'à 450 V » | gros clic + bourdonnement + impact |
| S15 | L16 | L'homme sanglé au bureau de l'examinateur (US Army, 1966) | I · 1966 · US Army | — | souffle inversé |
| S16 | L17 | Portrait de Stanley Milgram (1974) | A · 1974 · domaine public | **2009**, « reproduite jusqu'à 150 V » | papier |
| S17 | L18 | Un jeune homme face caméra (*Understand Your Emotions*, 1950) | I · 1950 · Prelinger | — | montée (riser), puis coupure sur l'outro |

Il y a 18 scènes : 12 films libres, 4 photos, 1 noir, 1 carton à remplacer (S07).

## 3. Prompts image (Nano Banana Pro, 2k, 9:16)

*En secours seulement : les scènes sont maintenant couvertes par des images libres (§ 2). Ne rien générer sans l'accord du propriétaire.*

Ajouter à chaque prompt le suffixe de style de la bible (§ 8). Règle commune : **aucun visage reconnaissable de personne réelle**.

- **S01** : extreme close-up of a man's index finger hesitating above a row of black bakelite toggle switches on a 1961 laboratory shock generator panel, small red pilot lamps, brushed aluminium faceplate, the finger slightly trembling, dark laboratory background
- **S02** : close-up of a young man's hand holding a pencil above a 1960s university questionnaire sheet on a wooden desk, warm desk lamp, blank paper with faint ruled lines, no readable text
- **S03** : wide low-angle view of a 1961 shock generator panel in near darkness, a single hard light from above grazing thirty toggle switches, deep shadows
- **S05** : empty 1961 courtroom in Jerusalem, wooden benches, a glass booth standing alone in the center lit by a cold overhead light, microphones on stands, documentary atmosphere, no people
- **S08** : close-up of a middle-aged man's forearm strapped with a worn leather strap to the wooden armrest of a heavy chair, a small metal electrode taped to the wrist, 1961 laboratory, hard side light
- **S09** : over-the-shoulder view of a man in a white 1961 shirt resting his hand on a toggle switch, in the soft-focus background a figure in a gray technician's coat holding a clipboard, cold fluorescent light
- **S11** : bare painted wall of a 1960s basement laboratory, single caged ceiling lamp, fine dust suspended in the light beam, a closed door at the edge of frame, oppressive silence
- **S12** : a man in a gray technician's coat seen from behind, standing perfectly still beside a laboratory table, clipboard in hand, calm posture, cold fluorescent light, 1961
- **S13** : extreme close-up of a man's temple and ear with beads of sweat, short 1960s haircut, white shirt collar, side light, tension
- **S14** : extreme close-up of the last toggle switch on a 1961 shock generator being pushed down by a finger, a red pilot lamp glowing, metallic reflections
- **S15** : an empty heavy wooden chair with unbuckled leather straps hanging from the armrests in a dim 1960s laboratory room, a door ajar letting in a thin blade of light
- **S17** : first-person view of a hand hovering above a single toggle switch in total darkness, one small aged-gold pilot lamp glowing, everything else black

## 4. Prompts Kling 4.5 (image → vidéo, 5 s, `start_image`)

- **S01** : slow push-in, the finger trembles slightly above the switches, a red lamp flickers once, dust drifts in the light
- **S05** : slow dolly forward toward the glass booth, light haze drifts, nothing else moves
- **S08** : the leather strap is pulled tight around the wrist by an unseen hand, slight tension in the fingers, static camera
- **S11** : static camera, the wall shudders faintly as if struck from the other side, dust falls from the ceiling in three pulses, then complete stillness
- **S12** : very slow push-in toward the man's back, he does not move, fluorescent light flickers subtly
- **S14** : the finger presses the switch down, the red lamp flares on, camera shake of a few pixels at the moment of contact
- **S17** : slow push-in toward the gold lamp, the hand trembles and hovers, the lamp pulses softly

## 5. Plan sonore

- **Voix :** ElevenLabs en direct (compte du propriétaire), `eleven_multilingual_v2`, stability 0,5, une génération par ligne, pauses réglées dans `production.json`. Voix à choisir par le propriétaire ; rien n'est généré sans son accord.
- **Musique :**
  - « Drone ambience, A » de Moulaythami (Freesound 546360, CC BY 4.0, crédité dans la description). `temp_music.py` le coupe au montage (silences, tic-tac de S12 à S14). Sans ce fichier, le script revient au drone en ré synthétisé maison.
  - Mixée à −17 dB sous la voix, avec ducking.
  - *En secours :* ElevenLabs Music (payant, seulement après accord). Prompt : « dark ambient instrumental, slow cello drones and low piano notes in D, sparse ticking, cold tension, no percussion hits, no melody climax, 90 seconds ».
- **Moments clés :**
  - S03 : impact plus coupure de la musique pendant 0,5 s.
  - S11 : la musique s'arrête totalement après les derniers coups, et le silence dure jusqu'à L12.
  - S14 : impact sur « soixante-cinq pour cent ».
  - S17 : riser jusqu'à l'outro (signature du Jester).
- **SFX :**
  - Kit de la marque : impact, whoosh, riser, papier, flick.
  - earshot : clics de relais, bourdonnement, coups dans un mur, grésillement de néon. Ils sont générés localement à partir de modèles appris sur des enregistrements du domaine public.
  - Coût : zéro crédit.
- **Sons réels de l'expérience (F9) :** l'article de 1963 décrit, à chaque manette, un voyant rouge, un bourdonnement électrique, une lumière bleue « voltage energizer » et des clics de relais. Le design sonore suit cette description.

## 6. Estimation du coût de la version finale (non dépensé)

| Poste | Quantité | Coût |
|---|---|---|
| Images et plans | archives et films libres | 0 crédit |
| Musique | drone CC BY 4.0 de Moulaythami (Freesound) | 0 crédit |
| Voix ElevenLabs (compte du propriétaire, offre Starter) | ~1 250 caractères, sur un quota de 40 000 par mois | 0 crédit Higgsfield ; à lancer seulement après accord |
| *Option* : S07 en reconstitution IA, si l'annonce de 1961 reste introuvable | 1 image Nano Banana Pro | ≈ 2,5 crédits Higgsfield, après accord |
| **Total** | | **0 crédit Higgsfield** (≈ 149 dans la version tout-IA prévue au départ) |

## 7. Durées mesurées (animatique du 19/12/2026, voix Piper temporaire)

**Total : 86,6 s, plus l'outro, soit 90,9 s.** C'est la limite haute des 90 s.
- Si la voix Gideon est plus lente, couper la seconde phrase de L05 (« Une question… »), soit −3 s environ.
- Mix : −14,1 LUFS intégrés, conforme à la cible.

| Scène | Début → fin (s) | Durée | Remarque Kling |
|---|---|---|---|
| S01 | 0,0 → 6,2 | 6,2 | 5 s ralenti (≤ 1,6×) |
| S02 | 6,2 → 10,9 | 4,8 | |
| S03 | 10,9 → 12,5 | 1,6 | |
| S04 | 12,5 → 14,8 | 2,3 | |
| S05 | 14,8 → 22,2 | 7,3 | 5 s ralenti |
| S06 | 22,2 → 25,3 | 3,2 | |
| S07 | 25,3 → 30,3 | 4,9 | |
| S08 | 30,3 → 36,0 | 5,7 | 5 s ralenti |
| S09 | 36,0 → 40,3 | 4,3 | |
| S10 | 40,3 → 44,3 | 4,0 | |
| S11 | 44,3 → 52,3 | 8,0 | 5 s ralenti à la limite : prévoir 1 s d'image fixe en fin |
| S12 | 52,3 → 62,1 | 9,9 | **Kling 10 s** (sinon l'image se fige 2 s) |
| S13 | 62,1 → 64,8 | 2,6 | |
| S14 | 64,8 → 69,2 | 4,4 | 5 s |
| S15 | 69,2 → 75,0 | 5,8 | Ken Burns |
| S16 | 75,0 → 81,8 | 6,9 | |
| S17 | 81,8 → 86,6 | 4,7 | 5 s |

**Silences de musique vérifiés dans le mix :**
- « Ils se trompaient. » (10,9–12,3 s) ;
- après les derniers coups contre le mur (49,5–52,3 s).
