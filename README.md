# Moshi – Suivi des dépenses

Application (PWA) pour téléphone et ordinateur pour suivre ses dépenses et dépôts.

## Fonctionnalités
- **Calendrier mensuel** : total des dépenses (rouge) et des dépôts (vert) affiché sur chaque jour, résumé du mois.
- **Ajout de plusieurs opérations d'un coup** : nom, entreprise, prix, catégorie ; chaque ligne peut être une dépense ou un dépôt.
- **Répétition** : chaque semaine ou chaque mois, sur N fois (loyer, abonnements, salaire…).
- **Solde du jour** (+ montant des opérations à venir) et solde de départ réglable.
- **Épargne & projets** (onglet 🎯 Budgets) : objectifs (épargne de précaution, investissement, voyage…) avec montant visé, date limite et calcul de ce qu'il faut mettre de côté chaque mois ; boutons Verser / Retirer.
- **Ce que je peux épargner / investir** : dépôts du mois − dépenses − déjà épargné − budgets pas encore dépensés, avec le repère « 20 % des revenus ».
- **Budgets mensuels par catégorie** (restau, loisirs, courses…) avec barre de progression et alerte en cas de dépassement.
- **Plusieurs comptes** (compte courant, livret…) avec le solde de chacun.
- **Import de relevés bancaires** : relevés de compte **PDF** (plusieurs comptes par relevé, colonnes Débit/Crédit, soldes), CSV, OFX ou QIF : solde repris du relevé, doublons ignorés en cas de réimport, entreprise et catégorie devinées depuis le libellé, corrections retenues et appliquées aux opérations du même commerçant. Le fichier est lu localement, rien n'est envoyé.
- **Liste** avec recherche, filtres par type et par mois.
- **Bilan** : dépenses par entreprise, par catégorie, et tableau des 12 derniers mois.
- Modification / suppression d'une opération (ou de toute une série répétée).
- **Export / import** d'une sauvegarde `.json` (pour passer du téléphone à l'ordinateur) et export `.csv` pour Excel.
- Fonctionne hors ligne et s'installe comme une application.

## Utilisation
Les données sont stockées localement dans le navigateur de chaque appareil.

En local : `python3 -m http.server` dans ce dossier puis ouvrir http://localhost:8000.

Pour l'avoir sur téléphone, héberger le dossier (ex. GitHub Pages : Settings → Pages → branche + dossier racine), ouvrir l'URL puis :
- **iPhone** : Safari → Partager → « Sur l'écran d'accueil »
- **Android** : Chrome → ⋮ → « Installer l'application »
- **Ordinateur** : icône d'installation dans la barre d'adresse (Chrome / Edge)

Lecture des PDF : [PDF.js](https://github.com/mozilla/pdf.js) (Apache-2.0), inclus dans `vendor/pdfjs/`.
