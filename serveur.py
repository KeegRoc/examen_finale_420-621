import os
import logging
from flask import Flask, send_from_directory
from flask_socketio import SocketIO, emit
from flask_cors import CORS
from dotenv import load_dotenv


# ── Configuration ──────────────────────────────────────────────────────────────

# Charge les variables du fichier .env
# Exemple :
# FLASK_HOST=0.0.0.0
# FLASK_PORT=5000
load_dotenv()

# Récupère l'adresse IP du serveur depuis .env
# Si rien n'est trouvé, utilise 0.0.0.0 par défaut
HOST = os.getenv("FLASK_HOST", "0.0.0.0")

# Récupère le port depuis .env
# int() convertit le texte "5000" en nombre 5000
PORT = int(os.getenv("FLASK_PORT", 5000))


# ── Logs ───────────────────────────────────────────────────────────────────────

# Configure les messages affichés dans le terminal
# Utile pour voir connexions, messages, erreurs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Crée le logger
logger = logging.getLogger(__name__)


# ── Application Flask ──────────────────────────────────────────────────────────

# Crée l'application Flask
# static_folder="static" indique où se trouve index.html
app = Flask(__name__, static_folder="static")

# Permet les connexions cross-origin (pas obligatoire local, mais sécuritaire)
CORS(app)

# Crée le serveur WebSocket avec Socket.IO
socketio = SocketIO(app, cors_allowed_origins="*")


# ── Route HTTP ─────────────────────────────────────────────────────────────────

# Quand l'utilisateur visite localhost:5000
# Flask retourne le fichier index.html
@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ── Données côté serveur ───────────────────────────────────────────────────────

# Dictionnaire qui garde le nombre de votes pour chaque option.
# Les clés sont les choix possibles : "A", "B" et "C".
# Les valeurs sont les compteurs de votes.
# Exemple après quelques votes :
# resultats = {
#     "A": 3,
#     "B": 1,
#     "C": 0
# }
resultats = {
    "A": 0,
    "B": 0,
    "C": 0
}

# Liste des pseudonymes qui ont déjà voté.
# Elle sert à empêcher un même pseudo de voter deux fois.
# Exemple :
# deja_vote = ["Alice", "Bob"]
deja_vote = []

# Nombre de clients actuellement connectés au serveur.
# On l'augmente dans connect et on le diminue dans disconnect.
nb_connectes = 0

# ── Événements WebSocket ───────────────────────────────────────────────────────

# Cet événement se déclenche automatiquement quand un client ouvre la page.
# Chaque onglet du navigateur crée sa propre connexion WebSocket.
@socketio.on("connect")
def on_connect():
    global nb_connectes

    # On ajoute 1 au nombre de clients connectés.
    nb_connectes += 1

    logger.info(f"Client connecté — {nb_connectes} client(s) en ligne")

    # RF1 : dès qu'un client se connecte, le serveur lui envoie
    # l'état actuel des votes.
    # Ici on utilise emit(), donc seul le nouveau client reçoit les résultats.
    emit("resultats", resultats)

    # RF5 : on envoie le nombre de connectés à tous les clients.
    socketio.emit("nb_connectes", nb_connectes)


# Cet événement se déclenche automatiquement quand un client ferme l'onglet,
# recharge la page ou perd la connexion WebSocket.
@socketio.on("disconnect")
def on_disconnect():
    global nb_connectes

    # On retire 1 au nombre de clients connectés.
    nb_connectes -= 1

    logger.info(f"Client déconnecté — {nb_connectes} client(s) en ligne")

    # On met à jour le nombre de connectés pour tous les clients restants.
    socketio.emit("nb_connectes", nb_connectes)


# Cet événement est déclenché quand le client clique sur un bouton de vote.
# Le client doit envoyer un objet comme :
# {
#     "pseudo": "Alice",
#     "choix": "A"
# }
@socketio.on("soumettre_vote")
def recevoir_vote(data):
    # On récupère le pseudonyme et le choix envoyés par le client.
    pseudo = data["pseudo"]
    choix = data["choix"]

    logger.info(f"Vote reçu : pseudo={pseudo}, choix={choix}")

    # RF6 : si ce pseudonyme a déjà voté, on refuse le vote.
    if pseudo in deja_vote:
        # emit() envoie l'erreur seulement au client qui a essayé de revoter.
        emit("erreur_vote", "Ce pseudonyme a déjà voté.")
        return

    # Si le pseudo n'a pas encore voté, on l'ajoute à la liste.
    deja_vote.append(pseudo)

    # On ajoute 1 vote à l'option choisie.
    # Exemple : si choix == "A", alors resultats["A"] augmente de 1.
    resultats[choix] += 1

    logger.info(f"Résultats mis à jour : {resultats}")

    # RF4 : on diffuse les nouveaux résultats à tous les clients connectés.
    socketio.emit("resultats", resultats)
# ── Lancement ──────────────────────────────────────────────────────────────────

# Point de départ du programme
if __name__ == "__main__":

    logger.info(f"Serveur démarré sur {HOST}:{PORT}")

    # Lance le serveur Flask + WebSocket
    socketio.run(app, host=HOST, port=PORT, debug=True)