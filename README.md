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
| `accounts/` | Inscription et activation par e-mail, connexion locale, espace de profil et gestion du mot de passe. Les comptes sont accessibles depuis l’administration Django. |
| `templates/` | Mise en page partagée par les applications. |

Les futures fonctionnalités, comme le catalogue ou les scénarios, auront leur propre application Django lorsqu’elles seront développées.

## Tester la gestion des comptes

### Préparer la base et exécuter les tests

Dans PowerShell, à la racine du dépôt, utilisez le Python de `.venv`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test accounts
```

Les tests Django utilisent une base dédiée. Attendez la sortie `OK` avant la recette manuelle.

### Vérifier le parcours dans le navigateur

Démarrez Django avec l’envoi des e-mails vers la console. Vous pourrez essayer l’activation et la réinitialisation avec une adresse de test, sans boîte mail réelle.

```powershell
$env:DJANGO_EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
.\.venv\Scripts\python.exe manage.py runserver
```

Ouvrez [l’accueil local](http://127.0.0.1:8000/) et gardez visible le terminal du serveur pour récupérer les liens. Choisissez un mot de passe dédié au projet.

| Étape | Action et résultat attendu |
| --- | --- |
| 1. Inscription | Sur [Créer un compte](http://127.0.0.1:8000/comptes/inscription/), essayez une adresse hors des domaines autorisés. Le formulaire doit la refuser. Inscrivez ensuite une adresse de test, par exemple `recette.comptes@utbm.fr`. Un lien d’activation apparaît dans le terminal. |
| 2. Activation | Essayez de vous connecter avant d’activer le compte. L’accès est refusé. Demandez un nouveau lien depuis la page de renvoi, ouvrez-le puis saisissez le mot de passe dédié et sa confirmation. Vérifiez qu’une confirmation différente est refusée avant de soumettre deux valeurs identiques. |
| 3. Connexion | Sur [Connexion](http://127.0.0.1:8000/comptes/connexion/), vérifiez qu’un mot de passe incorrect est refusé. Connectez-vous ensuite avec le bon mot de passe et la même adresse écrite en majuscules. Vérifiez que vous accédez à votre espace. |
| 4. Profil | Dans [votre profil](http://127.0.0.1:8000/comptes/profil/), modifiez quelques champs, enregistrez puis rechargez la page. Vérifiez que les données sont conservées. En fenêtre privée, ouvrez la même URL et vérifiez que la connexion est demandée. |
| 5. Changement de mot de passe | Depuis votre espace, ouvrez le formulaire de changement de mot de passe. Vérifiez qu’un mot de passe actuel incorrect est refusé. Enregistrez ensuite le nouveau mot de passe, déconnectez-vous et connectez-vous avec celui-ci. |
| 6. Réinitialisation | Depuis la page de connexion, ouvrez « Mot de passe oublié » et soumettez l’adresse du compte actif. Ouvrez le lien affiché par Django, choisissez un troisième mot de passe et connectez-vous. Vérifiez que l’ancien mot de passe est refusé et que le lien déjà utilisé ne permet plus de modifier le mot de passe. |

Pour tester la modération, créez un superutilisateur dans un second terminal à la racine du dépôt.

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Dans une fenêtre privée, utilisez ce compte sur [l’administration Django](http://127.0.0.1:8000/admin/). Sélectionnez le compte étudiant de test et appliquez l’action « Bloquer les comptes étudiants sélectionnés ». Vérifiez que l’étudiant ne peut plus accéder à son profil après rechargement, ni se reconnecter. Pour un compte déjà vérifié, l’action de réactivation rétablit l’accès. La suppression d’un compte de test supprime aussi son profil.

### Configurer les e-mails pour un environnement partagé

L’inscription accepte par défaut les adresses `@utbm.fr`. Les domaines autorisés se règlent avec `ACCOUNT_EMAIL_DOMAINS`, sous la forme d’une liste séparée par des virgules. Pour un envoi SMTP POUR les tests, Nous allons configurez le serveur, le port, l’utilisateur, le mot de passe et l’adresse d’expédition dans l’environnement qui exécute Django.

| Variable | Valeur ou rôle |
| --- | --- |
| `DJANGO_EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` pour l’envoi SMTP |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT` | Hôte et port fournis par le service SMTP |
| `DJANGO_EMAIL_HOST_USER`, `DJANGO_EMAIL_HOST_PASSWORD` | Identifiants fournis par le service SMTP |
| `DJANGO_EMAIL_USE_TLS` | `1` lorsque le service attend STARTTLS |
| `DJANGO_DEFAULT_FROM_EMAIL` | Adresse d’expédition autorisée par le service |

Gardez les identifiants dans la configuration de l’environnement. En développement, utilisez la [sortie console de Django](https://docs.djangoproject.com/en/5.2/topics/email/#console-backend).



Sur GitHub, ouvrez une pull request avec `main` comme base et `feat/comptes` comme branche de comparaison. Indiquez les migrations à appliquer et les vérifications effectuées, puis demandez une relecture. [Procédure GitHub de création d’une pull request](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request)

//////


url de la page chat http://127.0.0.1:8000/chat/
La page chat utilise le modèle Qwen3 4B en local via Ollama

Installation (Ubuntu/macOS) :
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen3:4b
```
Sous Windows : installer Ollama depuis https://ollama.com/download, puis lancer `ollama pull qwen3:4b`. 