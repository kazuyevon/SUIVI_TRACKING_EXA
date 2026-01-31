import imaplib
import email
import sys
from email.header import decode_header
from bs4 import BeautifulSoup
import requests
from datetime import datetime
import json
from login_ing import get_login
from login_mailbox import get_mailbox_login

# Récupération des en-têtes d'authentification via le module login_ing
headers = get_login()
if headers is None:
    input("Problème de login")
    sys.exit()

# Récupération des identifiants de la boîte mail via le module login_mailbox
username, password = get_mailbox_login()

# Paramètres de recherche de dates pour les commandes
order_date_begin = "2024-06-01+00:00:00"
date_du_jour = datetime.now().strftime("%Y-%m-%d")

# Initialisation des variables locales
bon_de_transport = []
url_transport = []
num_colis = []
ref_order = ""
num_order = ""
carriers = {"tnt": 12, "chronopost": 13}

try:
    # Connexion au serveur IMAP de Gmail en SSL
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(username, password)

    # Sélection de la boîte de réception
    mail.select("inbox")

    # Recherche de tous les messages dans la boîte de réception
    subject_search = 'ALL' 
    status, messages = mail.search(None, subject_search)

    if status != 'OK':
        print("Erreur lors de la recherche des e-mails :", messages)
    else:
        # Récupération de la liste des identifiants de mails
        mail_ids = messages[0].split()
        
        if not mail_ids:
            print("Aucun e-mail trouvé dans la boîte de réception.")
            input("Appuyer sur entrer pour quitter !")
        else:
            # Traitement systématique du premier mail de la liste (gestion par suppression/déplacement)
            for mail_id in mail_ids:
                good_mail_id = mail_ids[0]
                
                # Récupération du contenu brut du mail
                status, msg_data = mail.fetch(good_mail_id, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])
                
                # Décodage de l'objet du mail
                subject, encoding = decode_header(msg["Subject"])[0]
                if isinstance(subject, bytes):
                    subject = subject.decode(encoding if encoding else 'utf-8')
                
                # On ne traite que les mails d'expédition d'Exaprint
                if "Exaprint - Expédition de votre commande" in subject:
                    # Extraction du corps du mail (HTML privilégié)
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            if content_type == "text/html":
                                body = part.get_payload(decode=True).decode(part.get_content_charset() or 'utf-8')
                    else:
                        content_type = msg.get_content_type()
                        if content_type == "text/html":
                            body = msg.get_payload(decode=True).decode(msg.get_content_charset() or 'utf-8')
                    
                    # Nettoyage et parsing HTML du corps du mail
                    body = body.replace("\r", "").replace("\n", "")
                    soup = BeautifulSoup(body, 'html.parser')
                    
                    # Extraction des données de suivi dans le tableau HTML du mail
                    mail_elements = soup.find_all('div', class_='mail')[0]
                    table_elements = mail_elements.find_all('tbody')[0]
                    row_elements = table_elements.find_all('tr')
                    
                    bon_de_transport = []
                    url_transport = []
                    num_colis = []
                    ref_order = ""
                    num_order = ""
                    
                    for i, row in enumerate(row_elements):
                        tds = row.find_all('td')
                        bon_de_transport.append(tds[0].getText().replace(" ", ""))
                        url_transport.append(tds[0].find_all("a")[0].attrs['href'])
                        num_colis.append(tds[1].getText().replace(" ", ""))
                        if ref_order == "":
                            ref_order = tds[2].getText().replace(" ", "")
                        if num_order == "":
                            num_order = tds[3].getText().replace(" ", "")
                    
                    # Recherche de la commande correspondante via l'API backend
                    url_order = f"https://api.imprimerie-europeenne.com/v1/backend/orders?fields=id,order_no,printer_order_no,order_state_id,account_id,printer_id,services,invoice_id,name,total_amount_tax_exc,ordered_on,product_real_buying_price_tax_exc,quote_item_id,total_amount_tax_inc,discount_amount_tax_exc,product_amount_tax_exc,have_marker,created_at,updated_at,services_amount_tax_exc&contain=OrderStates,Printers[id,name,alias]&search={num_order}&ordered_dates[]={order_date_begin}&ordered_dates[]={date_du_jour}&printers[]=6&printers[]=15&printers[]=43&printers[]=16&printers[]=14&page=1&order=-created_at&limit=10"
                    
                    response = requests.get(url_order, headers=headers)
                    if response.status_code == 200:
                        data = response.json().get('data', [])
                        if len(data) > 0:
                            order_id = str(data[0]['id'])
                            # Récupération détaillée de la commande pour vérifier les trackings existants
                            url_detail = f"https://api.imprimerie-europeenne.com/v1/backend/orders/{order_id}?contain=OrderStates,OrderEvents,OrderEvents.OrderStates,OrderEvents.Users[id,firstname,lastname],ProductConfigurations,OrderTrackings,OrderTrackings.Carriers"
                            
                            response_detail = requests.get(url_detail, headers=headers)
                            if response_detail.status_code == 200:
                                order_data = response_detail.json().get('data', {})
                                order_no = order_data['order_no']
                                order_state_id = order_data['order_state_id']
                                order_trackings = order_data['order_trackings']
                                have_marker = order_data['have_marker']
                                
                                carrier_id = ""
                                # S'il n'y a pas encore de numéros de suivi enregistrés
                                if len(order_trackings) == 0:
                                    # Détection du transporteur (TNT ou Chronopost) via l'URL
                                    for url in url_transport:
                                        if "www.tnt.fr" in url:
                                            carrier_id = carriers['tnt']
                                        elif "chronopost" in url:
                                            carrier_id = carriers["chronopost"]
                                    
                                    is_ok = False
                                    # Insertion de chaque numéro de suivi via l'API
                                    for tracking in bon_de_transport:
                                        json_data = {
                                            "carrier_id": carrier_id,
                                            "order_id": order_id,
                                            "tracking": tracking
                                        }
                                        url_post_tracking = "https://api.imprimerie-europeenne.com/v1/backend/order-trackings"
                                        headers.update({'Content-Type': 'application/json'})
                                        req_tracking = requests.post(url_post_tracking, headers=headers, data=json.dumps(json_data))
                                        
                                        if req_tracking.status_code == 201:
                                            print(f"Insertion du numéro de suivi {tracking} pour la commande {order_no} réussie")
                                            is_ok = True
                                        else:
                                            print(f"Échec de l'insertion du suivi {tracking} pour la commande {order_no}")
                                            is_ok = False
                                    
                                    # Si l'insertion a réussi, on met à jour le statut de la commande
                                    if is_ok:
                                        # Passage au statut "Expédié" (ID 15) si applicable
                                        if order_state_id in [9, 10]: # Mise en impression ou Préparation transport
                                            url_update = f"https://api.imprimerie-europeenne.com/v1/backend/orders/{order_id}"
                                            order_update = {"id": order_id, "order_state_id": 15, "send_email": False}
                                            requests.put(url_update, headers=headers, data=order_update)
                                        
                                        # Retrait du marqueur visuel sur le backend
                                        if have_marker:
                                            url_marker = f"https://api.imprimerie-europeenne.com/v1/backend/orders/{order_id}"
                                            requests.put(url_marker, headers=headers, data='{"have_marker":false}')
                                            
                                else:
                                    print(f"Le suivi pour la commande {order_no} est déjà renseigné")
                                
                                # Déplacement du mail traité vers le dossier "COMMANDE EN EXPEDITION"
                                mail.copy(good_mail_id, '"COMMANDE EN EXPEDITION"')
                                mail.store(good_mail_id, '+FLAGS', '\\Deleted')
                                mail.expunge()
                                print(f"Mail archivé pour la commande {order_no}")
                else:
                    print("Aucun mail de suivi pertinent trouvé")
            
            input("Appuyer sur entrer pour quitter !")

except imaplib.IMAP4.error as e:
    print("Erreur IMAP :", e)

finally:
    # Déconnexion sécurisée du serveur mail
    try:
        mail.logout()
    except:
        pass

