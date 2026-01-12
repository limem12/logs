from flask import Blueprint, render_template, jsonify, current_app
import logging

dashboard_bp = Blueprint('dashboard', __name__)
logger = logging.getLogger(__name__)

@dashboard_bp.route('/')
def index():
    """Page d'accueil - Dashboard"""
    return render_template('pages/dashboard.html')

@dashboard_bp.route('/api/stats', methods=['GET'])
def get_stats():
    """Obtenir les statistiques globales"""
    try:
        # Stats Elasticsearch
        es_stats = current_app.es_client.get_stats()
        
        # Stats MongoDB
        files_stats = current_app.mongo_client.get_files_stats()
        
        return jsonify({
            'success': True,
            'data': {
                'elasticsearch': es_stats,
                'files': files_stats
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
