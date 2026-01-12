"""
Client Redis
"""
import redis
import json
import logging
from functools import wraps
from config import Config

logger = logging.getLogger(__name__)

class RedisClient:
    """Classe pour gérer les interactions avec Redis"""
    
    def __init__(self):
        """Initialiser la connexion Redis"""
        self.client = redis.Redis(
            host=Config.REDIS_HOST,
            port=Config.REDIS_PORT,
            db=Config.REDIS_DB,
            decode_responses=True
        )
        self.default_ttl = Config.REDIS_CACHE_TTL
        logger.info(f"Connexion à Redis: {Config.REDIS_HOST}")
    
    def ping(self):
        """Vérifier la connexion"""
        return self.client.ping()
    
    # ===== Cache de résultats de recherche =====
    
    def cache_search_results(self, cache_key, results, ttl=None):
        """
        Mettre en cache les résultats d'une recherche
        
        Args:
            cache_key: Clé unique pour cette recherche
            results: Résultats à cacher
            ttl: Durée de vie en secondes
        """
        if ttl is None:
            ttl = self.default_ttl
        
        try:
            self.client.setex(
                cache_key,
                ttl,
                json.dumps(results)
            )
            logger.info(f"Résultats mis en cache: {cache_key}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la mise en cache: {e}")
            return False
    
    def get_cached_search_results(self, cache_key):
        """
        Récupérer les résultats d'une recherche depuis le cache
        
        Args:
            cache_key: Clé de la recherche
        
        Returns:
            Résultats ou None si non trouvé
        """
        try:
            cached = self.client.get(cache_key)
            if cached:
                logger.info(f"Résultats trouvés en cache: {cache_key}")
                return json.loads(cached)
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du cache: {e}")
            return None
    
    def invalidate_cache(self, pattern):
        """
        Invalider les clés de cache correspondant à un pattern
        
        Args:
            pattern: Pattern Redis (ex: search:*)
        """
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
                logger.info(f"Cache invalidé: {len(keys)} clés supprimées")
            return len(keys)
        except Exception as e:
            logger.error(f"Erreur lors de l'invalidation du cache: {e}")
            return 0
    
    # ===== Gestion des sessions =====
    
    def set_session(self, session_id, data, ttl=3600):
        """
        Enregistrer une session utilisateur
        
        Args:
            session_id: ID de session
            data: Données de session
            ttl: Durée de vie en secondes (default: 1 heure)
        """
        key = f"session:{session_id}"
        try:
            self.client.setex(key, ttl, json.dumps(data))
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'enregistrement de la session: {e}")
            return False
    
    def get_session(self, session_id):
        """Récupérer une session"""
        key = f"session:{session_id}"
        try:
            data = self.client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de la session: {e}")
            return None
    
    def delete_session(self, session_id):
        """Supprimer une session"""
        key = f"session:{session_id}"
        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la suppression de la session: {e}")
            return False
    
    # ===== Rate limiting =====
    
    def check_rate_limit(self, identifier, limit=100, window=3600):
        """
        Vérifier le rate limit
        
        Args:
            identifier: Identifiant unique (IP, user_id, etc.)
            limit: Nombre maximal de requêtes
            window: Fenêtre de temps en secondes
        
        Returns:
            Tuple (allowed: bool, remaining: int)
        """
        key = f"ratelimit:{identifier}"
        
        try:
            # Incrémenter le compteur
            current = self.client.incr(key)
            
            # Définir l'expiration si c'est la première requête
            if current == 1:
                self.client.expire(key, window)
            
            # Vérifier la limite
            remaining = max(0, limit - current)
            allowed = current <= limit
            
            return allowed, remaining
        
        except Exception as e:
            logger.error(f"Erreur lors du rate limiting: {e}")
            # En cas d'erreur, autoriser la requête
            return True, limit
    
    # ===== File d'attente pour traitement asynchrone =====
    
    def enqueue_task(self, queue_name, task_data):
        """
        Ajouter une tâche à la file d'attente
        
        Args:
            queue_name: Nom de la queue
            task_data: Données de la tâche
        """
        try:
            self.client.rpush(queue_name, json.dumps(task_data))
            logger.info(f"Tâche ajoutée à la queue: {queue_name}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout à la queue: {e}")
            return False
    
    def dequeue_task(self, queue_name, timeout=0):
        """
        Récupérer une tâche depuis la file d'attente
        
        Args:
            queue_name: Nom de la queue
            timeout: Temps d'attente en secondes (0 = non-bloquant)
        
        Returns:
            Données de la tâche ou None
        """
        try:
            if timeout > 0:
                result = self.client.blpop(queue_name, timeout)
                if result:
                    return json.loads(result[1])
            else:
                result = self.client.lpop(queue_name)
                if result:
                    return json.loads(result)
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la récupération depuis la queue: {e}")
            return None
    
    def get_queue_length(self, queue_name):
        """Obtenir la longueur d'une queue"""
        try:
            return self.client.llen(queue_name)
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de la longueur: {e}")
            return 0
    
    # ===== Statistiques =====
    
    def increment_counter(self, key, amount=1):
        """Incrémenter un compteur"""
        try:
            return self.client.incr(key, amount)
        except Exception as e:
            logger.error(f"Erreur lors de l'incrémentation: {e}")
            return 0
    
    def get_counter(self, key):
        """Récupérer la valeur d'un compteur"""
        try:
            value = self.client.get(key)
            return int(value) if value else 0
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du compteur: {e}")
            return 0
    
    # ===== Décorateur de cache =====
    
    @staticmethod
    def cache_result(ttl=None, key_prefix='cache'):
        """
        Décorateur pour mettre en cache le résultat d'une fonction
        
        Usage:
            @RedisClient.cache_result(ttl=300, key_prefix='stats')
            def get_stats():
                # ... code ...
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Créer une clé de cache unique
                cache_key = f"{key_prefix}:{func.__name__}"
                if args:
                    cache_key += f":{':'.join(str(arg) for arg in args)}"
                if kwargs:
                    cache_key += f":{':'.join(f'{k}={v}' for k, v in sorted(kwargs.items()))}"
                
                # Essayer de récupérer depuis le cache
                redis_client = RedisClient()
                cached = redis_client.get_cached_search_results(cache_key)
                if cached is not None:
                    return cached
                
                # Exécuter la fonction et cacher le résultat
                result = func(*args, **kwargs)
                redis_client.cache_search_results(cache_key, result, ttl)
                
                return result
            
            return wrapper
        return decorator
