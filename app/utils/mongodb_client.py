"""
Client MongoDB
"""
from pymongo import MongoClient
from datetime import datetime
import logging
from config import Config

logger = logging.getLogger(__name__)

class MongoDBClient:
    """Classe pour gérer les interactions avec MongoDB"""
    
    def __init__(self):
        """Initialiser la connexion MongoDB"""
        self.client = MongoClient(Config.MONGODB_URI)
        self.db = self.client[Config.MONGODB_DB]
        
        # Collections
        self.files_collection = self.db['uploaded_files']
        self.searches_collection = self.db['search_history']
        self.dashboards_collection = self.db['user_dashboards']
        
        logger.info(f"Connexion à MongoDB: {Config.MONGODB_HOST}")
    
    def ping(self):
        """Vérifier la connexion"""
        self.client.admin.command('ping')
        return True
    
    # ===== Gestion des fichiers uploadés =====
    
    def save_uploaded_file(self, filename, file_info):
        """
        Enregistrer les métadonnées d'un fichier uploadé
        
        Args:
            filename: Nom du fichier
            file_info: Dictionnaire avec les infos du fichier
        
        Returns:
            ID du document créé
        """
        document = {
            'filename': filename,
            'original_filename': file_info.get('original_filename'),
            'size': file_info.get('size'),
            'file_type': file_info.get('file_type'),
            'upload_date': datetime.utcnow(),
            'status': file_info.get('status', 'uploaded'),
            'log_count': file_info.get('log_count', 0),
            'index_name': file_info.get('index_name'),
            'error_message': file_info.get('error_message')
        }
        
        result = self.files_collection.insert_one(document)
        logger.info(f"Fichier enregistré: {filename}")
        return str(result.inserted_id)
    
    def get_uploaded_files(self, limit=100, skip=0, status=None):
        """
        Récupérer la liste des fichiers uploadés
        
        Args:
            limit: Nombre de fichiers à retourner
            skip: Nombre de fichiers à sauter
            status: Filtre par statut (optionnel)
        
        Returns:
            Liste de fichiers
        """
        query = {}
        if status:
            query['status'] = status
        
        files = list(self.files_collection.find(query)
                     .sort('upload_date', -1)
                     .skip(skip)
                     .limit(limit))
        
        # Convertir ObjectId en string
        for file in files:
            file['_id'] = str(file['_id'])
        
        return files
    
    def get_file_by_id(self, file_id):
        """Récupérer un fichier par son ID"""
        from bson.objectid import ObjectId
        
        try:
            file = self.files_collection.find_one({'_id': ObjectId(file_id)})
            if file:
                file['_id'] = str(file['_id'])
            return file
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du fichier: {e}")
            return None
    
    def update_file_status(self, file_id, status, log_count=None, error_message=None):
        """Mettre à jour le statut d'un fichier"""
        from bson.objectid import ObjectId
        
        update_data = {
            'status': status,
            'updated_at': datetime.utcnow()
        }
        
        if log_count is not None:
            update_data['log_count'] = log_count
        
        if error_message:
            update_data['error_message'] = error_message
        
        result = self.files_collection.update_one(
            {'_id': ObjectId(file_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    def get_files_stats(self):
        """Obtenir des statistiques sur les fichiers"""
        total = self.files_collection.count_documents({})
        uploaded = self.files_collection.count_documents({'status': 'uploaded'})
        processing = self.files_collection.count_documents({'status': 'processing'})
        completed = self.files_collection.count_documents({'status': 'completed'})
        failed = self.files_collection.count_documents({'status': 'failed'})
        
        return {
            'total': total,
            'uploaded': uploaded,
            'processing': processing,
            'completed': completed,
            'failed': failed
        }
    
    # ===== Gestion de l'historique de recherche =====
    
    def save_search(self, search_data):
        """
        Enregistrer une recherche dans l'historique
        
        Args:
            search_data: Dictionnaire avec les paramètres de recherche
        
        Returns:
            ID de la recherche
        """
        document = {
            'query': search_data.get('query'),
            'filters': search_data.get('filters'),
            'results_count': search_data.get('results_count'),
            'search_date': datetime.utcnow(),
            'user_id': search_data.get('user_id'),
            'execution_time': search_data.get('execution_time')
        }
        
        result = self.searches_collection.insert_one(document)
        return str(result.inserted_id)
    
    def get_search_history(self, limit=50, user_id=None):
        """
        Récupérer l'historique des recherches
        
        Args:
            limit: Nombre de recherches à retourner
            user_id: Filtrer par utilisateur (optionnel)
        
        Returns:
            Liste de recherches
        """
        query = {}
        if user_id:
            query['user_id'] = user_id
        
        searches = list(self.searches_collection.find(query)
                        .sort('search_date', -1)
                        .limit(limit))
        
        for search in searches:
            search['_id'] = str(search['_id'])
        
        return searches
    
    def get_popular_searches(self, limit=10):
        """Obtenir les recherches les plus populaires"""
        pipeline = [
            {
                '$group': {
                    '_id': '$query',
                    'count': {'$sum': 1},
                    'last_search': {'$max': '$search_date'}
                }
            },
            {
                '$sort': {'count': -1}
            },
            {
                '$limit': limit
            }
        ]
        
        results = list(self.searches_collection.aggregate(pipeline))
        return results
    
    # ===== Gestion des dashboards personnalisés =====
    
    def save_dashboard(self, dashboard_data):
        """Enregistrer un dashboard personnalisé"""
        document = {
            'name': dashboard_data.get('name'),
            'description': dashboard_data.get('description'),
            'widgets': dashboard_data.get('widgets', []),
            'layout': dashboard_data.get('layout'),
            'user_id': dashboard_data.get('user_id'),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow(),
            'is_public': dashboard_data.get('is_public', False)
        }
        
        result = self.dashboards_collection.insert_one(document)
        return str(result.inserted_id)
    
    def get_dashboards(self, user_id=None):
        """Récupérer les dashboards"""
        query = {}
        if user_id:
            query['$or'] = [
                {'user_id': user_id},
                {'is_public': True}
            ]
        
        dashboards = list(self.dashboards_collection.find(query)
                          .sort('updated_at', -1))
        
        for dashboard in dashboards:
            dashboard['_id'] = str(dashboard['_id'])
        
        return dashboards
    
    def update_dashboard(self, dashboard_id, update_data):
        """Mettre à jour un dashboard"""
        from bson.objectid import ObjectId
        
        update_data['updated_at'] = datetime.utcnow()
        
        result = self.dashboards_collection.update_one(
            {'_id': ObjectId(dashboard_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    def delete_dashboard(self, dashboard_id):
        """Supprimer un dashboard"""
        from bson.objectid import ObjectId
        
        result = self.dashboards_collection.delete_one(
            {'_id': ObjectId(dashboard_id)}
        )
        
        return result.deleted_count > 0
