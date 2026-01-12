"""
Routes pour l'upload de fichiers
"""
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
import shutil
from datetime import datetime
import logging

upload_bp = Blueprint('upload', __name__)
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'csv', 'json', 'txt', 'log'}

def allowed_file(filename):
    """Vérifier si l'extension du fichier est autorisée"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@upload_bp.route('/', methods=['GET'])
def upload_page():
    """Page d'upload"""
    from flask import render_template
    return render_template('pages/upload.html')

@upload_bp.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Endpoint pour uploader un fichier
    """
    # Vérifier qu'un fichier a été envoyé
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'Aucun fichier fourni'
        }), 400
    
    file = request.files['file']
    
    # Vérifier que le fichier a un nom
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'Nom de fichier vide'
        }), 400
    
    # Vérifier l'extension
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'Type de fichier non autorisé. Extensions autorisées: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400
    
    try:
        # Sécuriser le nom de fichier
        original_filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{original_filename}"
        
        # Créer le dossier uploads s'il n'existe pas
        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        # Sauvegarder le fichier temporairement
        temp_path = os.path.join(upload_folder, filename)
        file.save(temp_path)
        
        # Obtenir la taille du fichier
        file_size = os.path.getsize(temp_path)
        
        # Vérifier la taille
        max_size = current_app.config.get('MAX_CONTENT_LENGTH', 104857600)
        if file_size > max_size:
            os.remove(temp_path)
            return jsonify({
                'success': False,
                'error': f'Fichier trop volumineux. Taille maximale: {max_size / 1024 / 1024:.0f}MB'
            }), 400
        
        # Déterminer le type de fichier
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        
        # Prévisualiser les premières lignes
        preview = []
        try:
            with open(temp_path, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if i >= 10:  # Limiter à 10 lignes
                        break
                    preview.append(line.strip())
        except Exception as e:
            logger.warning(f"Impossible de prévisualiser le fichier: {e}")
        
        # Enregistrer les métadonnées dans MongoDB
        file_info = {
            'original_filename': original_filename,
            'size': file_size,
            'file_type': file_extension,
            'status': 'uploaded',
            'log_count': 0,
            'index_name': f"logs-saas-app-{datetime.now().strftime('%Y.%m.%d')}"
        }
        
        file_id = current_app.mongo_client.save_uploaded_file(filename, file_info)
        
        # Copier le fichier vers le dossier surveillé par Logstash
        logstash_folder = '/app/uploads'  # Monté dans Docker
        os.makedirs(logstash_folder, exist_ok=True)
        logstash_path = os.path.join(logstash_folder, filename)
        shutil.copy2(temp_path, logstash_path)
        
        logger.info(f"Fichier uploadé avec succès: {filename} (ID: {file_id})")
        
        return jsonify({
            'success': True,
            'message': 'Fichier uploadé avec succès',
            'data': {
                'file_id': file_id,
                'filename': filename,
                'original_filename': original_filename,
                'size': file_size,
                'file_type': file_extension,
                'preview': preview[:10],
                'upload_date': datetime.utcnow().isoformat()
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de l'upload: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Erreur lors de l\'upload: {str(e)}'
        }), 500

@upload_bp.route('/api/files', methods=['GET'])
def get_files():
    """
    Récupérer la liste des fichiers uploadés
    """
    try:
        # Paramètres de pagination
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 50, type=int)
        status = request.args.get('status', None)
        
        skip = (page - 1) * limit
        
        # Récupérer les fichiers depuis MongoDB
        files = current_app.mongo_client.get_uploaded_files(
            limit=limit,
            skip=skip,
            status=status
        )
        
        # Obtenir les statistiques
        stats = current_app.mongo_client.get_files_stats()
        
        return jsonify({
            'success': True,
            'data': {
                'files': files,
                'stats': stats,
                'page': page,
                'limit': limit
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des fichiers: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@upload_bp.route('/api/files/<file_id>', methods=['GET'])
def get_file(file_id):
    """
    Récupérer les détails d'un fichier
    """
    try:
        file = current_app.mongo_client.get_file_by_id(file_id)
        
        if not file:
            return jsonify({
                'success': False,
                'error': 'Fichier non trouvé'
            }), 404
        
        return jsonify({
            'success': True,
            'data': file
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de la récupération du fichier: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@upload_bp.route('/api/files/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """
    Supprimer un fichier
    """
    try:
        # Récupérer les infos du fichier
        file = current_app.mongo_client.get_file_by_id(file_id)
        
        if not file:
            return jsonify({
                'success': False,
                'error': 'Fichier non trouvé'
            }), 404
        
        # Supprimer le fichier physique
        filename = file.get('filename')
        if filename:
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            if os.path.exists(file_path):
                os.remove(file_path)
        
        # Mettre à jour le statut dans MongoDB
        current_app.mongo_client.update_file_status(file_id, 'deleted')
        
        logger.info(f"Fichier supprimé: {filename}")
        
        return jsonify({
            'success': True,
            'message': 'Fichier supprimé avec succès'
        }), 200
    
    except Exception as e:
        logger.error(f"Erreur lors de la suppression: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
