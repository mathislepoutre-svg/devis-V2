# app_students.py - Application Flask pour les élèves
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from datetime import datetime, timedelta
import uuid
import os
from functools import wraps
from models import Devis, DevisItem, Facture
from pdf_generator_students import generate_student_style_devis, generate_pdf_facture
from pdf_generator_students import generate_student_style_devis, generate_pdf_facture, generate_pdf_devis

# Créer l'application Flask
app = Flask(__name__)
CORS(app)  # Permet les requêtes depuis d'autres domaines

# Configuration
app.config['UPLOAD_FOLDER'] = 'generated'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Clés API (à stocker dans des variables d'environnement en production)
API_KEY_1 = os.environ.get('API_KEY_1', 'your-secret-key-1-here')
API_KEY_2 = os.environ.get('API_KEY_2', 'your-secret-key-2-here')

# --- DEBUG : afficher les variables d'environnement pour vérifier ---
print("========== DEBUG ENV ==========")
print("API_KEY_1 =", API_KEY_1)
print("API_KEY_2 =", API_KEY_2)
print("===============================")

# Thèmes disponibles
THEMES_DISPONIBLES = ['bleu', 'vert', 'rouge', 'violet', 'orange', 'noir']


def require_api_keys(f):
    """Décorateur pour vérifier les 2 clés API"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        key1 = request.headers.get('X-API-Key-1')
        key2 = request.headers.get('X-API-Key-2')

        # --- DEBUG AUTH ---
        print("---- DEBUG AUTH ----")
        print("Header reçu 1 :", key1)
        print("Header reçu 2 :", key2)
        print("Variable Flask 1 :", API_KEY_1)
        print("Variable Flask 2 :", API_KEY_2)
        print("--------------------")

        if not key1 or not key2:
            return jsonify({"error": "Clés API manquantes"}), 401

        if key1 != API_KEY_1 or key2 != API_KEY_2:
            return jsonify({"error": "Clés API invalides"}), 401

        return f(*args, **kwargs)
    return decorated_function


@app.route('/', methods=['GET'])
def documentation():
    """Page d'accueil avec la documentation de l'API"""
    doc = {
        "titre": "🧾 API Générateur de Devis - Version Formation",
        "description": "API simple pour générer des devis PDF avec un design professionnel",
        "version": "1.0.0",
        "author": "Formation Développement Web",
        "endpoints": {
            "GET /": "Cette documentation",
            "GET /health": "Vérifier l'état de l'API",
            "GET /api/themes": "Obtenir la liste des thèmes disponibles",
            "GET /api/exemple": "Obtenir un exemple de données JSON",
            "POST /api/devis": "Créer un devis personnalisé",
            "POST /api/facture": "Créer une facture personnalisée",
            "POST /api/test": "Générer un devis de test rapide",
            "GET /api/test-auth": "Tester l'authentification avec les clés API"
        },
        "authentification": {
            "description": "Cette API nécessite 2 clés API dans les headers",
            "headers_requis": {
                "X-API-Key-1": "Votre première clé API",
                "X-API-Key-2": "Votre deuxième clé API"
            },
        },
        "champs_obligatoires": ["client_nom", "items"],
        "formats_supportes": ["pdf", "docx"],
        "themes_disponibles": THEMES_DISPONIBLES
    }
    return jsonify(doc), 200


@app.route('/health', methods=['GET'])
def health_check():
    """Vérifier que l'API fonctionne correctement"""
    return jsonify({
        "status": "healthy",
        "message": "✅ API Devis Formation - Tout fonctionne !",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "version": "1.0.0"
    }), 200


@app.route('/api/devis', methods=['POST'])
@require_api_keys
def create_devis():
    """Créer un devis personnalisé avec les données fournies"""
    try:
        data = request.json
        if not data:
            return jsonify({"error": "❌ Aucune donnée reçue"}), 400

        theme = data.get('theme', 'bleu')
        if theme not in THEMES_DISPONIBLES:
            theme = 'bleu'

        if not data.get('client_nom'):
            return jsonify({"error": "❌ Le champ 'client_nom' est obligatoire"}), 400
        if not data.get('items') or len(data.get('items', [])) == 0:
            return jsonify({"error": "❌ Au moins un article est requis"}), 400

        devis = Devis(
            numero=data.get('numero', f"D-{datetime.now().year}-{str(uuid.uuid4())[:3]}"),
            date_emission=data.get('date_emission', datetime.now().strftime('%d/%m/%Y')),
            date_expiration=data.get('date_expiration', (datetime.now() + timedelta(days=30)).strftime('%d/%m/%Y')),
            fournisseur_nom=data.get('fournisseur_nom', 'Infinytia'),
            fournisseur_adresse=data.get('fournisseur_adresse', '61 Rue De Lyon'),
            fournisseur_ville=data.get('fournisseur_ville', '75012 Paris, FR'),
            fournisseur_email=data.get('fournisseur_email', 'contact@infinytia.com'),
            fournisseur_siret=data.get('fournisseur_siret', '93968736400017'),
            fournisseur_telephone=data.get('fournisseur_telephone', '+33 1 23 45 67 89'),
            client_nom=data.get('client_nom'),
            client_adresse=data.get('client_adresse', ''),
            client_ville=data.get('client_ville', ''),
            client_siret=data.get('client_siret', ''),
            client_tva=data.get('client_tva', ''),
            client_telephone=data.get('client_telephone', ''),
            client_email=data.get('client_email', ''),
            logo_url=data.get('logo_url', ''),
            banque_nom=data.get('banque_nom', 'BNP Paribas'),
            banque_iban=data.get('banque_iban', 'FR76 3000 4008 2800 0123 4567 890'),
            banque_bic=data.get('banque_bic', 'BNPAFRPPXXX'),
            conditions_paiement=data.get('conditions_paiement', 'Paiement à 30 jours'),
            penalites_retard=data.get('penalites_retard', "En cas de retard de paiement, une pénalité de 3 fois le taux d'intérêt légal sera appliquée"),
            texte_intro=data.get('texte_intro', ''),
            texte_conclusion=data.get('texte_conclusion', 'Nous restons à votre disposition pour toute information complémentaire.'),
            items=[]
        )

        for item_data in data.get('items', []):
            item = DevisItem(
                description=item_data.get('description'),
                details=item_data.get('details', []),
                quantite=item_data.get('quantite', 1),
                prix_unitaire=item_data.get('prix_unitaire', 0),
                tva_taux=item_data.get('tva_taux', 20),
                remise=item_data.get('remise', 0)
            )
            devis.items.append(item)

        devis.calculate_totals()
        output_format = data.get('format', 'pdf').lower()

        if output_format == 'pdf':
            filename = generate_pdf_devis(devis, theme=theme)
            mimetype = 'application/pdf'
        else:
            return jsonify({"error": "Format non supporté"}), 400

        return send_file(filename, mimetype=mimetype, as_attachment=True,
                         download_name=f"devis_{devis.numero}_{theme}.{output_format}")

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/test-auth', methods=['GET'])
@require_api_keys
def test_auth():
    """Endpoint pour tester l'authentification"""
    return jsonify({"message": "Authentification réussie!"}), 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "❌ Endpoint non trouvé",
        "message": "Consultez la documentation sur '/' pour voir les endpoints disponibles"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": "❌ Erreur serveur",
        "message": "Une erreur interne s'est produite"
    }), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
