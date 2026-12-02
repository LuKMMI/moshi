# Prospects Haute-Marne

Trouve les commerces, artisans et PME de Haute-Marne (52) **sans site web**, les classe **par métier** et **par avis Google**, et crée en un clic un site vitrine pour chacun.

## Démarrage

**Windows :** double-cliquez sur `lancer.bat` (installe, demande les clés une fois, ouvre l'interface).

```bash
npm install
cp .env.example .env      # renseignez les clés (optionnelles)
npm run collect           # récupère / met à jour data/prospects.json
npm start                 # http://localhost:3000
```

## Sources de données

| Étape | Source | Coût | Ce qu'elle apporte |
|---|---|---|---|
| 1 | [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr) (État) | gratuit | tous les établissements actifs du 52, code NAF → branche de métier, adresse, GPS |
| 2 | OpenStreetMap (Overpass) | gratuit | commerces qui déclarent déjà un site → exclus |
| 3 | Google Places API (New), `GOOGLE_PLACES_API_KEY` | payant | note, nombre d'avis, téléphone, **site web réel** |

Filtres appliqués : grands groupes, ETI et réseaux de plus de 5 établissements exclus ; les entreprises qui ont **refusé la prospection commerciale** ou dont les données ne sont pas diffusables sont exclues (RGPD).

Google Places facture chaque recherche (le champ site web relève du tarif « Pro/Enterprise »). `GOOGLE_LIMIT` (300 par défaut) plafonne les appels par exécution, et les résultats sont mis en cache dans `data/prospects.json` : relancer `npm run collect` ne revérifie que les nouveaux.

Statut « site web » : `non` = fiche Google trouvée sans site (prospect confirmé), `inconnu` = pas encore vérifié, `oui` = a déjà un site.

**Score** = note Google × log10(1 + nombre d'avis) : un commerce bien noté avec beaucoup d'avis et sans site est le meilleur prospect.

## Génération de site

Le bouton **Créer le site** écrit `sites/<siret>/index.html` :
- avec `ANTHROPIC_API_KEY` : Claude (`claude-opus-5-5`) conçoit une page sur mesure (repli serveur automatique si la requête est refusée) ;
- sans clé : modèle HTML intégré, adapté à la branche de métier.

Les informations inconnues (horaires, prix, etc.) sont marquées `[À compléter]` : rien n'est inventé.

## Interface

- **Tableau de bord** : chiffre d'affaires, prospects, taux de signature, graphiques (métiers, présence web, entonnoir, CA par mois, villes), relances et meilleurs prospects.
- **Prospects** : la liste filtrable, avec la fiche de chaque commerce.
- **Clients & SEO** : pour chaque site publié, score SEO (12 points), vitesse PageSpeed, visites des 30 derniers jours (Cloudflare Web Analytics, gratuit et sans cookie : renseignez `CLOUDFLARE_ACCOUNT_ID` et `CLOUDFLARE_API_TOKEN`).
- À chaque publication : données structurées LocalBusiness, canonique, Open Graph, `sitemap.xml`, `robots.txt`.

## Suivi et démarchage

Cliquez sur un nom ou sur **Fiche** :
- **Suivi** : statut (à contacter → contacté → intéressé → devis envoyé → signé / refusé), date de relance, notes. Les prospects à relancer apparaissent en haut (⏰). Enregistré dans `data/suivi.json`.
- **Site** : créer la maquette, puis **Publier en ligne** sur Netlify (gratuit) pour envoyer un lien au commerçant. L'adresse reste la même si vous republiez.
- **Rédiger e-mail, SMS et script d'appel** : textes personnalisés (Claude, ou modèle si pas de clé), boutons Copier / ouvrir la messagerie.
- **Faire un devis** : page modifiable, mémorise vos coordonnées et tarifs, « Enregistrer en PDF » via l'impression du navigateur.

**Jeton Netlify** (pour publier) : créez un compte gratuit sur netlify.com → *User settings → Applications → Personal access tokens → New access token*, puis collez-le quand `lancer.bat` le demande (ou dans `.env` : `NETLIFY_TOKEN=...`).

Vos données (`data/prospects.json`, `data/suivi.json`, `sites/`, `.env`) restent sur votre ordinateur et ne sont jamais envoyées sur GitHub ; `data/seed.json` est la liste de départ.

## Autres fonctions

- **🗺 Carte** : les prospects affichés (filtrez par ville) pour préparer une tournée ; couleur = statut.
- **⬇ Exporter (Excel)** : vos prospects suivis en CSV (`/api/export.csv?tout` pour toute la liste). Le suivi est aussi sauvegardé à chaque lancement dans `data/sauvegardes/` (30 derniers jours).
- **Facebook seulement 🔥** : commerces dont la seule présence web est une page Facebook/Instagram, prioritaires.
- **Sites à moderniser** : filtre « Avec site », puis *Analyser le site actuel* (Google PageSpeed, gratuit ; activez « PageSpeed Insights API » dans le même projet Google Cloud).
- **Nom de domaine libre ?** : vérifie `.fr` et `.com` dans les registres officiels (RDAP).
- **Maquettes** : jusqu'à 4 photos et 3 avis Google réels du commerce (avec leurs auteurs, comme l'exige Google), et des mentions légales en pied de page.
- **Mise à jour rapide** : le bouton ne fait que la vérification Google ; l'annuaire est rechargé automatiquement une fois par mois (`node collect.mjs --annuaire` pour forcer).
- **Sécurité** : l'interface n'est accessible que depuis votre ordinateur.

## Conformité

- **Google** : note, avis et téléphone Google sont effacés au bout de 30 jours (seul l'identifiant du lieu est gardé) et revérifiés. Les photos et avis Google ne servent qu'à la maquette : la publication avertit s'il en reste.
- **RGPD** : les e-mails et SMS indiquent la source des coordonnées et « STOP pour ne plus être contacté » ; statut **Pas un prospect** pour retirer définitivement un commerce.
- **Avant publication** : alerte s'il reste des « [À compléter] ».
- **Factures** : depuis le devis (« Transformer en facture »), numérotées F-AAAA-0001 sans trou, non modifiables une fois émises, avec les mentions obligatoires ; liste et suivi des paiements dans Clients & SEO.
- **Formulaire de contact** ajouté aux sites publiés (Netlify Forms, gratuit jusqu'à 100 messages/mois) : activez « Form detection » dans Netlify (Site → Forms) puis republiez ; réglez l'e-mail de notification du commerçant.

## Après la signature

- **✏️ Modifier le site** (fiche → Site) : cliquez sur un texte pour le changer, sur une photo pour la remplacer, puis *Enregistrer et republier*. « Régénérer » demande confirmation sur un site modifié.
- **Relier le domaine** (après *Publier en ligne*) : configure Netlify et affiche les 2 enregistrements DNS à créer chez le registrar (OVH → Zone DNS).
- **QR code avis Google** : carte à imprimer pour le comptoir (lien direct « Laisser un avis ») + QR du site.

## Outils d'agent installés

- `.claude/skills/ponytail` : [Ponytail](https://github.com/DietrichGebert/ponytail) (MIT), règles du « développeur senior paresseux ».
- `.claude/skills/graphify` : [Graphify](https://github.com/Graphify-Labs/graphify), graphe de connaissances du code dans `graphify-out/` (`pip install graphifyy`, puis `graphify update .`).
