# Suivi Tracking EXA (Exaprint)

## Problématique métier

Avant l'automatisation par ce script, une collègue du service client devait rechercher manuellement les numéros de suivi pour chaque commande de cet atelier (Exaprint), puis les copier et les coller un par un dans le back-office. Ce processus était chronophage et source d'erreurs.

Ce projet automatise cette tâche répétitive en récupérant les informations directement depuis les e-mails d'expédition et en mettant à jour le système via API.

## Fonctionnalités

- **Lecture des e-mails** : Se connecte à une boîte Gmail via IMAP pour rechercher les notifications d'expédition d'Exaprint.
- **Parsing HTML** : Extrait les informations de suivi (numéro de bon de transport, transporteur, référence commande) du corps HTML du mail.
- **Mise à jour API** : 
    - Insère les numéros de suivi dans le système via l'API.
    - Met à jour le statut de la commande en "Expédié".
    - Retire les marqueurs visuels (markers) sur le backend.
- **Archivage** : Déplace le mail traité vers un dossier spécifique ("COMMANDE EN EXPEDITION") pour éviter les doublons.

## Prérequis

- Python 3.x
- Un compte Gmail avec accès IMAP activé.
- Les dépendances listées dans `requirements.txt`.

## Installation

1. Clonez le dépôt.
2. Installez les dépendances :
   ```bash
   pip install -r requirements.txt
   ```
3. Assurez-vous que les fichiers `login_ing.py` et `login_mailbox.py` sont présents.
4. Configurez vos identifiants dans `config.data` (API) et `config_mailbox.data` (e-mail).

## Utilisation

Lancez le script principal :
```bash
python delivery_number.py
```

## Configuration

Le script utilise des fichiers `.data` externes pour les identifiants afin de ne pas stocker de données sensibles dans le code source. Assurez-vous que ces fichiers sont listés dans votre `.gitignore`.
