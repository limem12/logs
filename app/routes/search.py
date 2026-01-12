from flask import Blueprint, request, jsonify, current_app, render_template
import logging
import time

search_bp = Blueprint('search', __name__)
logger = logging.getLogger(__name__)

@search_bp.route('/', methods=['GET'])
def search_page():
    """Page de recherche"""
    return render_template('pages/search.html')

@search_bp.route('/api/search', methods=['GET', 'POST'])
def search_logs():
    """Rechercher des logs"""
    try:
        # Récupérer les paramètres
        if request.method == 'POST':
            data = request.get_json()
            query = data.get('query', '')
            filters = data.get('filters', {})
        else:
            query = request.args.get('query', '')
            filters = {
                'level': request.args.get('level'),
                'service': request.args.get('service'),
                'date_from': request.args.get('date_from'),
                'date_to': request.args.get('date_to')
            }
        
        page = request.args.get('page', 1, type=int)
        size = request.args.get('size', 50, type=int)
        
        start_time = time.time()
        
        # Rechercher dans Elasticsearch
        results = current_app.es_client.search_logs(
            query=query,
            filters=filters,
            page=page,
            size=size
        )
        
        execution_time = time.time() - start_time
        
        # Sauvegarder dans l'historique
        current_app.mongo_client.save_search({
            'query': query,
            'filters': filters,
            'results_count': results['total'],
            'execution_time': execution_time
        })
        
        return jsonify({
            'success': True,
            'data': results,
            'execution_time': execution_time
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de la recherche: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
