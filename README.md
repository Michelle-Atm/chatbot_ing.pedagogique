# Conseiller UE UTBM

Socle Django 5.2 LTS du projet tutoré. La page d’accueil présente le projet et sert de point d’entrée pour les futures fonctionnalités.

## Démarrer en local

Prérequis de développement : Git et Python 3.12. Dans le terminal PowerShell de VS Code, à la racine du dépôt :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Sous macOS ou Linux, créer l’environnement avec `python3.12 -m venv .venv`, puis remplacer `.\.venv\Scripts\python.exe` par `.venv/bin/python`.

Ouvrir [la page d’accueil](http://127.0.0.1:8000/). Dans VS Code, sélectionner l’interpréteur Python du dossier `.venv`. Pour vérifier la configuration, lancer `manage.py check` avec cet interpréteur.

SQLite sert au développement local. Chaque membre a sa propre base, créée par les migrations. Le serveur de développement écoute par défaut sur la machine locale.

## Organisation

| Dossier | Responsabilité |
| --- | --- |
| `config/` | Configuration Django et routes principales. Les applications déclarent leurs propres routes. |
| `pages/` | Page d’accueil, gabarits et styles propres aux pages. |
| `accounts/` | Modèle de compte lié à Django Auth et enregistré dans l’administration. La connexion étudiante par e-mail sera développée dans cette application. |
| `templates/` | Mise en page partagée par les applications. |

Les futures fonctionnalités, comme le catalogue ou les scénarios, auront leur propre application Django lorsqu’elles seront développées.

## Travailler à deux

1. Si le dépôt distant est vide, désigner une personne pour publier le premier commit sur `main`.
2. Une fois `main` partagée, la mettre à jour avant chaque tâche. Créer une branche par fonctionnalité, par exemple `feat/catalogue` ou `feat/comptes`.
3. Ouvrir une pull request courte vers `main`. L’autre personne peut relire les changements avant la fusion.
4. Si vous modifiez le même modèle, coordonnez la migration. Les migrations vont dans Git avec le modèle qui change. Les environnements virtuels, les bases locales et les secrets restent sur vos machines.
