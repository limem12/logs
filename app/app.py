"""
SaaS Log Monitoring Platform - Main Application
"""
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from datetime import datetime
import os
import logging

# Import des modules
from config import Config
from utils.elasticsearch_client import ElasticsearchClient
from utils.mongodb_client import MongoDBClient
from utils.redis_client import RedisClient
from routes import upload_bp, search_bp, api_bp, dashboard_bp

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def create_app():
    """Factory function pour créer l'application Flask"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Enable CORS
    CORS(app)
    
    # Initialiser les clients
    app.es_client = ElasticsearchClient()
    app.mongo_client = MongoDBClient()
    app.redis_client = RedisClient()
    
    # Enregistrer les blueprints
    app.register_blueprint(upload_bp, url_prefix='/upload')
    app.register_blueprint(search_bp, url_prefix='/search')
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(dashboard_bp)
    
    # Route principale
    @app.route('/')
    def index():
        """Page d'accueil"""
        return render_template('pages/dashboard.html')
    
    # Health check
    @app.route('/health')
    def health():
        """Health check endpoint"""
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'services': {}
        }
        
        # Check Elasticsearch
        try:
            es_health = app.es_client.get_health()
            health_status['services']['elasticsearch'] = {
                'status': 'up',
                'cluster_status': es_health.get('status', 'unknown')
            }
        except Exception as e:
            health_status['status'] = 'degraded'
            health_status['services']['elasticsearch'] = {
                'status': 'down',
                'error': str(e)
            }
        
        # Check MongoDB
        try:
            app.mongo_client.ping()
            health_status['services']['mongodb'] = {'status': 'up'}
        except Exception as e:
            health_status['status'] = 'degraded'
            health_status['services']['mongodb'] = {
                'status': 'down',
                'error': str(e)
            }
        
        # Check Redis
        try:
            app.redis_client.ping()
            health_status['services']['redis'] = {'status': 'up'}
        except Exception as e:
            health_status['status'] = 'degraded'
            health_status['services']['redis'] = {
                'status': 'down',
                'error': str(e)
            }
        
        return jsonify(health_status)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return render_template('pages/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal error: {error}")
        return render_template('pages/500.html'), 500
    
    logger.info("Application Flask initialisée avec succès")
    return app

# Créer l'application
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
