from flask import Blueprint, jsonify, current_app, request
import logging

api_bp = Blueprint('api', __name__)
logger = logging.getLogger(__name__)

@api_bp.route('/logs', methods=['GET'])
def get_logs():
    """API: Liste des logs"""
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 50, type=int)
    
    results = current_app.es_client.search_logs(page=page, size=size)
    return jsonify(results)

@api_bp.route('/logs/<log_id>', methods=['GET'])
def get_log(log_id):
    """API: Détail d'un log"""
    log = current_app.es_client.get_log_by_id(log_id)
    if log:
        return jsonify({'success': True, 'data': log})
    return jsonify({'success': False, 'error': 'Log non trouvé'}), 404

@api_bp.route('/files', methods=['GET'])
def get_files():
    """API: Liste des fichiers"""
    files = current_app.mongo_client.get_uploaded_files(limit=100)
    return jsonify({'success': True, 'data': files})

@api_bp.route('/stats', methods=['GET'])
def get_stats():
    """API: Statistiques"""
    es_stats = current_app.es_client.get_stats()
    files_stats = current_app.mongo_client.get_files_stats()
    
    return jsonify({
        'success': True,
        'data': {
            'elasticsearch': es_stats,
            'files': files_stats
        }
    })
