"""
Module de récupération des identifiants de la boîte mail.

Ce module permet de charger les identifiants IMAP depuis le fichier 'config_mailbox.data'.
"""

import os
import sys

def get_mailbox_login():
    """
    Récupère les identifiants de connexion à la boîte mail depuis le fichier config.
    
    Returns:
        tuple: (username, password)
    """
    username = None
    password = None
    
    config_file = 'config_mailbox.data'
    
    if os.path.exists(config_file):
        with open(config_file, 'r') as file:
            for line in file:
                # Ignorer les commentaires et les lignes vides
                if not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    if key == 'username':
                        username = value
                    elif key == 'password':
                        password = value
    else:
        print(f"Le fichier de configuration {config_file} n'a pas été trouvé.")
        sys.exit()
        
    if not username or not password:
        print(f"Identifiants incomplets dans {config_file}.")
        sys.exit()
        
    return username, password
