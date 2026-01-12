"""
Client Elasticsearch
"""
from elasticsearch import Elasticsearch
from datetime import datetime, timedelta
import logging
from config import Config

logger = logging.getLogger(__name__)

class ElasticsearchClient:
    """Classe pour gérer les interactions avec Elasticsearch"""
    
    def __init__(self):
        """Initialiser la connexion Elasticsearch"""
        self.client = Elasticsearch([Config.ELASTICSEARCH_URL])
        self.index_prefix = Config.ELASTICSEARCH_INDEX_PREFIX
        logger.info(f"Connexion à Elasticsearch: {Config.ELASTICSEARCH_URL}")
    
    def get_health(self):
        """Vérifier la santé du cluster"""
        return self.client.cluster.health()
    
    def create_index_template(self):
        """Créer un template d'index pour les logs SaaS"""
        template = {
            "index_patterns": [f"{self.index_prefix}-*"],
            "template": {
                "settings": {
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                    "index.refresh_interval": "5s"
                },
                "mappings": {
                    "properties": {
                        "@timestamp": {"type": "date"},
                        "timestamp": {"type": "date"},
                        "level": {"type": "keyword"},
                        "service": {"type": "keyword"},
                        "endpoint": {"type": "keyword"},
                        "method": {"type": "keyword"},
                        "status_code": {"type": "integer"},
                        "response_time": {"type": "float"},
                        "user_id": {"type": "keyword"},
                        "client_id": {"type": "keyword"},
                        "ip_address": {"type": "ip"},
                        "message": {"type": "text"},
                        "log_message": {"type": "text"},
                        "exception": {"type": "text"},
                        "stack_trace": {"type": "text"},
                        "sql_query": {"type": "text"},
                        "query_duration": {"type": "float"},
                        "source_type": {"type": "keyword"},
                        "tags": {"type": "keyword"}
                    }
                }
            }
        }
        
        try:
            self.client.indices.put_index_template(
                name=f"{self.index_prefix}-template",
                body=template
            )
            logger.info("Template d'index créé avec succès")
        except Exception as e:
            logger.error(f"Erreur lors de la création du template: {e}")
    
    def search_logs(self, query=None, filters=None, page=1, size=50, sort_by='@timestamp', sort_order='desc'):
        """
        Rechercher des logs dans Elasticsearch
        
        Args:
            query: Texte de recherche
            filters: Dictionnaire de filtres (level, service, date_from, date_to)
            page: Numéro de page
            size: Nombre de résultats par page
            sort_by: Champ de tri
            sort_order: Ordre de tri (asc/desc)
        
        Returns:
            Dictionnaire avec les résultats et métadonnées
        """
        # Construire la requête
        must_clauses = []
        
        # Recherche full-text
        if query:
            must_clauses.append({
                "multi_match": {
                    "query": query,
                    "fields": ["message", "log_message", "exception", "endpoint"]
                }
            })
        
        # Filtres
        filter_clauses = []
        
        if filters:
            # Filtre par niveau
            if filters.get('level'):
                filter_clauses.append({
                    "term": {"level": filters['level']}
                })
            
            # Filtre par service
            if filters.get('service'):
                filter_clauses.append({
                    "term": {"service": filters['service']}
                })
            
            # Filtre par date
            if filters.get('date_from') or filters.get('date_to'):
                date_range = {}
                if filters.get('date_from'):
                    date_range['gte'] = filters['date_from']
                if filters.get('date_to'):
                    date_range['lte'] = filters['date_to']
                
                filter_clauses.append({
                    "range": {"@timestamp": date_range}
                })
        
        # Construire la requête complète
        if not must_clauses:
            must_clauses.append({"match_all": {}})
        
        body = {
            "query": {
                "bool": {
                    "must": must_clauses,
                    "filter": filter_clauses
                }
            },
            "sort": [{sort_by: {"order": sort_order}}],
            "from": (page - 1) * size,
            "size": size
        }
        
        try:
            # Rechercher dans tous les index correspondants
            response = self.client.search(
                index=f"{self.index_prefix}-*",
                body=body
            )
            
            # Formater les résultats
            hits = response['hits']['hits']
            total = response['hits']['total']['value']
            
            results = []
            for hit in hits:
                source = hit['_source']
                source['_id'] = hit['_id']
                results.append(source)
            
            return {
                'logs': results,
                'total': total,
                'page': page,
                'size': size,
                'pages': (total + size - 1) // size
            }
        
        except Exception as e:
            logger.error(f"Erreur lors de la recherche: {e}")
            return {
                'logs': [],
                'total': 0,
                'page': page,
                'size': size,
                'pages': 0,
                'error': str(e)
            }
    
    def get_log_by_id(self, log_id, index=None):
        """Récupérer un log par son ID"""
        try:
            if index:
                response = self.client.get(index=index, id=log_id)
            else:
                # Rechercher dans tous les index
                response = self.client.search(
                    index=f"{self.index_prefix}-*",
                    body={
                        "query": {"ids": {"values": [log_id]}},
                        "size": 1
                    }
                )
                if response['hits']['total']['value'] > 0:
                    return response['hits']['hits'][0]['_source']
                return None
            
            return response['_source']
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du log: {e}")
            return None
    
    def get_stats(self):
        """Obtenir des statistiques globales"""
        try:
            # Nombre total de logs
            total_response = self.client.count(index=f"{self.index_prefix}-*")
            total_logs = total_response['count']
            
            # Logs aujourd'hui
            today = datetime.utcnow().date()
            today_response = self.client.count(
                index=f"{self.index_prefix}-*",
                body={
                    "query": {
                        "range": {
                            "@timestamp": {
                                "gte": today.isoformat(),
                                "lt": (today + timedelta(days=1)).isoformat()
                            }
                        }
                    }
                }
            )
            logs_today = today_response['count']
            
            # Logs avec erreurs
            error_response = self.client.count(
                index=f"{self.index_prefix}-*",
                body={
                    "query": {
                        "terms": {"level": ["ERROR", "CRITICAL"]}
                    }
                }
            )
            error_logs = error_response['count']
            
            return {
                'total_logs': total_logs,
                'logs_today': logs_today,
                'error_logs': error_logs
            }
        
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des stats: {e}")
            return {
                'total_logs': 0,
                'logs_today': 0,
                'error_logs': 0
            }
    
    def get_aggregations(self, agg_type, field, size=10):
        """
        Obtenir des agrégations
        
        Args:
            agg_type: Type d'agrégation (terms, date_histogram, etc.)
            field: Champ sur lequel agréger
            size: Nombre de résultats
        """
        try:
            body = {
                "size": 0,
                "aggs": {
                    "result": {
                        agg_type: {
                            "field": field,
                            "size": size
                        }
                    }
                }
            }
            
            response = self.client.search(
                index=f"{self.index_prefix}-*",
                body=body
            )
            
            return response['aggregations']['result']
        
        except Exception as e:
            logger.error(f"Erreur lors de l'agrégation: {e}")
            return None
