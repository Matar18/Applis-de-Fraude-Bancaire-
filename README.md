# BankSafe

Application web de **détection de fraude bancaire** combinant un modèle de machine learning et une interface Django. Chaque transaction saisie est analysée en temps réel pour estimer sa probabilité d'être frauduleuse.

**Démo en ligne** : [applis-de-fraude-bancaire.onrender.com](https://applis-de-fraude-bancaire.onrender.com) (mode démo, voir [Déploiement](#déploiement))

## Pourquoi ce projet

Avec l'essor des paiements numériques, les banques doivent identifier les transactions suspectes rapidement, sans pénaliser les clients légitimes. BankSafe couvre toute la chaîne : constitution des données, analyse exploratoire, comparaison de modèles, évaluation, puis intégration du modèle dans une vraie application web exploitable, avec une interface d'analyse, un historique consultable et un dashboard de suivi.

## Résultats du modèle

Random Forest évalué sur un jeu de test de 2 000 transactions jamais vues (5 % de fraudes), seuil de décision à 0,5 :

| Métrique | Valeur |
|---|---|
| ROC-AUC | 0,992 |
| PR-AUC | 0,910 |
| Rappel (fraudes détectées) | 86 % |
| Précision (alertes justifiées) | 77,5 % |
| F1 (classe fraude) | 0,815 |

Comparaison par validation croisée stratifiée (5 plis) sur le jeu d'entraînement :

| Modèle | PR-AUC | ROC-AUC | Précision | Rappel | F1 |
|---|---|---|---|---|---|
| **Random Forest** | **0,894** | **0,988** | **0,783** | 0,835 | **0,808** |
| Régression logistique | 0,844 | 0,979 | 0,447 | **0,918** | 0,601 |
| Arbre de décision | 0,706 | 0,879 | 0,490 | 0,852 | 0,620 |

Toute la démarche (données, analyse exploratoire, comparaison des modèles, choix du seuil, importance des variables) est détaillée dans le notebook [`notebooks/entrainement_modele.ipynb`](notebooks/entrainement_modele.ipynb).

## Fonctionnalités

- **Analyse d'une transaction** : formulaire (montant, heure, nombre de transactions sur 24 h, distance du domicile, pays étranger, nouvelle carte) → prédiction de fraude avec probabilité et niveau de risque.
- **Historique** : liste des transactions analysées, filtrable par statut (toutes / fraudes / légitimes).
- **Dashboard** : statistiques globales (taux de fraude, montants moyens) et graphiques (répartition fraude/légitime, comparaison des montants moyens) via Chart.js.

## Stack technique

| Composant | Technologie |
|---|---|
| Données et modélisation | pandas, matplotlib, scikit-learn 1.8 (Pipeline `StandardScaler` + `RandomForestClassifier`) |
| Backend | Django 6.1, modèle chargé via `joblib` |
| Frontend | Bootstrap 5, Bootstrap Icons, Chart.js |
| Base de données | SQLite |
| Déploiement | Render, gunicorn, WhiteNoise |

## Structure du projet

```
├── notebooks/
│   └── entrainement_modele.ipynb   # Données, analyse, comparaison et entraînement du modèle
├── data/
│   └── transactions_synthetiques.csv
└── APP_Fraud/
    ├── manage.py
    ├── APP_Fraud/                  # Configuration Django (settings, urls, wsgi/asgi)
    ├── detector/                   # App principale
    │   ├── models.py               # Modèle Transaction
    │   ├── forms.py                # Formulaire d'analyse
    │   ├── views.py                # Vues : analyse, historique, dashboard
    │   ├── tests.py                # Tests automatisés
    │   └── urls.py
    ├── ml_model/
    │   └── fraud_model.pkl         # Pipeline scikit-learn entraîné
    └── templates/detector/         # Templates (predict, history, dashboard, base)
```

## Installation et lancement

```bash
cd APP_Fraud
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

L'application est ensuite accessible sur http://127.0.0.1:8000/.

Lancer les tests :

```bash
python manage.py test detector
```

Ré-entraîner le modèle (régénère `data/` et `ml_model/fraud_model.pkl`) :

```bash
pip install pandas matplotlib jupyter
cd notebooks
jupyter notebook entrainement_modele.ipynb
```

## Modèle de machine learning

**Données.** Les données bancaires réelles sont confidentielles, et les jeux publics les plus connus contiennent des variables anonymisées (V1 à V28) impossibles à saisir dans un formulaire. Le modèle est donc entraîné sur un **jeu synthétique de 10 000 transactions** (5 % de fraudes), généré à partir de comportements de fraude connus : montants élevés, transactions nocturnes, éloignement du domicile, transactions à l'étranger, nouvelle carte, rafales de transactions. Les distributions des deux classes se recouvrent volontairement pour que le problème reste réaliste.

**Variables d'entrée** (dans cet ordre) : `montant`, `heure`, `nb_transactions_24h`, `distance_domicile`, `pays_etranger` (0/1), `nouvelle_carte` (0/1).

**Déséquilibre des classes.** Échantillonnage stratifié, pondération des classes (`class_weight="balanced_subsample"`) et évaluation sur la PR-AUC plutôt que sur l'exactitude.

**Seuil et niveaux de risque.** Une transaction est classée frauduleuse au-delà de 50 % de probabilité. L'interface affiche un niveau de risque : faible (< 30 %), modéré (< 50 %), élevé (< 80 %), très élevé (≥ 80 %). Le notebook montre le compromis précision / rappel pour d'autres seuils.

Le pipeline est chargé une seule fois au démarrage (`detector/views.py`) depuis `ml_model/fraud_model.pkl`, avec la même version de scikit-learn que celle utilisée pour l'entraînement.

## Déploiement

L'application est hébergée sur [Render](https://render.com) (plan gratuit) depuis ce dépôt GitHub, avec déploiement automatique à chaque push sur `main`.

**Configuration du service Render :**

| Paramètre | Valeur |
|---|---|
| Root Directory | `APP_Fraud` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python manage.py migrate --noinput && python manage.py seed_transactions && gunicorn APP_Fraud.wsgi` |

> La migration et le seed sont relancés à **chaque démarrage** (pas seulement au build) car le plan gratuit Render utilise un disque éphémère : la base SQLite est réinitialisée à chaque redémarrage du conteneur. `seed_transactions` (voir `detector/management/commands/`) recrée alors un jeu fixe de 6 transactions d'exemple (via `update_or_create` sur leur référence, donc sans doublons), pour que le dashboard et l'historique ne soient jamais vides après une remise en veille.

**Variables d'environnement :**

| Variable | Valeur | Rôle |
|---|---|---|
| `SECRET_KEY` | générée aléatoirement | Clé secrète Django, ne jamais utiliser celle par défaut en production |
| `DEBUG` | `False` | Désactive les pages d'erreur détaillées |
| `ALLOWED_HOSTS` | `*` (ou le domaine exact) | Domaines autorisés à servir l'application |
| `DEMO_MODE` | `True` | Voir ci-dessous |

**Mode démo (`DEMO_MODE=True`)** : sur la démo publique, chaque transaction soumise est bien analysée par le modèle et le résultat affiché en direct, mais **rien n'est enregistré en base** (voir `detector/views.py`). Les visiteurs peuvent donc tester l'outil sans jamais pouvoir modifier ou supprimer l'historique et le dashboard partagés. Un bandeau dans l'interface prévient l'utilisateur de ce comportement.

**Limitations connues de l'hébergement gratuit :**
- **Mise en veille** : l'instance se met en pause après une période d'inactivité ; la première requête suivante peut prendre jusqu'à ~50 secondes le temps qu'elle redémarre.
- **Disque éphémère** : aucune donnée n'est conservée entre deux redémarrages (cohérent avec le mode démo).

## Limites et pistes d'amélioration

- **Données synthétiques** : les performances reflètent les règles de génération, pas la réalité d'une banque. L'étape suivante serait de ré-entraîner le pipeline sur des données réelles anonymisées.
- **Variables** : un système réel utiliserait l'historique de chaque client (montant habituel, commerçants fréquents, appareils connus).
- **Base de données SQLite** : adaptée à une démo, pas à un usage bancaire réel à volume.
- **Pas d'authentification** : toutes les pages sont publiques (acceptable pour une démo en `DEMO_MODE`, à revoir avant tout usage avec de vraies données).
