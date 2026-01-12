#!/usr/bin/env python3
"""
Script de génération de données de test pour l'application SaaS
Génère des logs réalistes au format CSV et JSON
"""
import random
import json
import csv
from datetime import datetime, timedelta

# Configuration
NUM_LOGS = 10000
OUTPUT_CSV = 'data/uploads/test_logs.csv'
OUTPUT_JSON = 'data/uploads/test_logs.json'

# Données de référence pour générer des logs réalistes
ENDPOINTS = [
    '/api/v1/users',
    '/api/v1/users/{id}',
    '/api/v1/orders',
    '/api/v1/orders/{id}',
    '/api/v1/products',
    '/api/v1/products/{id}',
    '/api/v1/auth/login',
    '/api/v1/auth/logout',
    '/api/v1/dashboard',
    '/api/v1/settings',
    '/api/v1/reports',
    '/api/v1/analytics',
    '/dashboard',
    '/settings',
    '/profile',
    '/',
]

METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']

SERVICES = [
    'web-app',
    'api-gateway',
    'auth-service',
    'db-proxy',
    'notification-service',
    'payment-service'
]

LOG_LEVELS = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

# Pondération pour rendre les données réalistes
LEVEL_WEIGHTS = [10, 60, 20, 8, 2]  # Plus d'INFO, moins de CRITICAL
STATUS_CODES = [200, 200, 200, 200, 201, 204, 400, 401, 403, 404, 500, 502, 503]

MESSAGES = {
    'INFO': [
        'Request processed successfully',
        'User authenticated',
        'Data retrieved from cache',
        'Database query executed',
        'File uploaded successfully',
        'Email sent successfully'
    ],
    'WARNING': [
        'Slow database query detected',
        'Cache miss - fetching from database',
        'Rate limit approaching threshold',
        'Deprecated API endpoint used',
        'High memory usage detected'
    ],
    'ERROR': [
        'Database connection timeout',
        'Failed to send email notification',
        'Invalid request parameters',
        'Authentication failed',
        'File upload failed - invalid format',
        'External API request failed'
    ],
    'CRITICAL': [
        'Database connection lost',
        'Out of memory error',
        'Service unavailable',
        'Critical security breach detected',
        'Data corruption detected'
    ]
}

EXCEPTIONS = [
    'ConnectionError: Failed to connect to database',
    'TimeoutError: Request timeout after 30s',
    'ValueError: Invalid input format',
    'KeyError: Missing required field "user_id"',
    'FileNotFoundError: Configuration file not found',
    'PermissionError: Insufficient permissions'
]

def generate_log_entry(index):
    """Générer une entrée de log réaliste"""
    # Timestamp aléatoire dans les 7 derniers jours
    timestamp = datetime.now() - timedelta(
        days=random.randint(0, 7),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59)
    )
    
    # Niveau de log
    level = random.choices(LOG_LEVELS, weights=LEVEL_WEIGHTS)[0]
    
    # Service
    service = random.choice(SERVICES)
    
    # Endpoint et méthode
    endpoint = random.choice(ENDPOINTS)
    method = random.choice(METHODS)
    
    # Code de statut HTTP
    if level in ['ERROR', 'CRITICAL']:
        status_code = random.choice([400, 401, 403, 404, 500, 502, 503])
    else:
        status_code = random.choice([200, 200, 200, 201, 204])
    
    # Temps de réponse (plus lent pour les erreurs)
    if level in ['ERROR', 'CRITICAL']:
        response_time = round(random.uniform(1000, 5000), 2)
    elif level == 'WARNING':
        response_time = round(random.uniform(500, 3000), 2)
    else:
        response_time = round(random.uniform(50, 1000), 2)
    
    # User ID
    user_id = f"user_{random.randint(1, 1000)}"
    
    # Message
    if level in MESSAGES:
        message = random.choice(MESSAGES[level])
    else:
        message = "Debug information"
    
    # Exception (uniquement pour ERROR et CRITICAL)
    exception = None
    stack_trace = None
    if level in ['ERROR', 'CRITICAL'] and random.random() > 0.5:
        exception = random.choice(EXCEPTIONS)
        stack_trace = f"Traceback (most recent call last):\n  File \"app.py\", line {random.randint(10, 500)}\n    {exception}"
    
    log_entry = {
        'timestamp': timestamp.isoformat(),
        'level': level,
        'service': service,
        'endpoint': endpoint,
        'method': method,
        'status_code': status_code,
        'response_time': response_time,
        'user_id': user_id,
        'message': message
    }
    
    # Ajouter exception et stack_trace pour JSON
    if exception:
        log_entry['exception'] = exception
        log_entry['stack_trace'] = stack_trace
    
    return log_entry

def generate_csv_file():
    """Générer un fichier CSV de logs"""
    print(f"Génération de {NUM_LOGS} logs au format CSV...")
    
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['timestamp', 'level', 'service', 'endpoint', 'method', 
                      'status_code', 'response_time', 'user_id', 'message']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        
        for i in range(NUM_LOGS):
            log_entry = generate_log_entry(i)
            # Retirer les champs non présents dans CSV
            log_entry.pop('exception', None)
            log_entry.pop('stack_trace', None)
            writer.writerow(log_entry)
            
            if (i + 1) % 1000 == 0:
                print(f"  {i + 1} logs générés...")
    
    print(f"✓ Fichier CSV créé: {OUTPUT_CSV}")

def generate_json_file():
    """Générer un fichier JSON de logs"""
    print(f"Génération de {NUM_LOGS} logs au format JSON...")
    
    logs = []
    for i in range(NUM_LOGS):
        log_entry = generate_log_entry(i)
        logs.append(log_entry)
        
        if (i + 1) % 1000 == 0:
            print(f"  {i + 1} logs générés...")
    
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as jsonfile:
        for log in logs:
            jsonfile.write(json.dumps(log) + '\n')
    
    print(f"✓ Fichier JSON créé: {OUTPUT_JSON}")

def print_statistics():
    """Afficher des statistiques sur les données générées"""
    print("\n=== Statistiques ===")
    print(f"Nombre total de logs: {NUM_LOGS}")
    print(f"Période: 7 derniers jours")
    print(f"Services: {len(SERVICES)}")
    print(f"Endpoints: {len(ENDPOINTS)}")
    print("\nRépartition par niveau:")
    for i, level in enumerate(LOG_LEVELS):
        percentage = (LEVEL_WEIGHTS[i] / sum(LEVEL_WEIGHTS)) * 100
        print(f"  {level}: ~{percentage:.1f}%")

if __name__ == '__main__':
    print("=" * 60)
    print("Générateur de données de test - SaaS Log Monitoring")
    print("=" * 60)
    
    generate_csv_file()
    print()
    generate_json_file()
    
    print_statistics()
    
    print("\n" + "=" * 60)
    print("✓ Génération terminée avec succès!")
    print("=" * 60)
