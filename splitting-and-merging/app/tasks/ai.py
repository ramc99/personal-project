from celery import shared_task
from flask import current_app
import os, uuid, requests, json

@shared_task(bind=True)
def ollama_chat(self, prompt, model='phi3'):
    """Send a chat prompt to an Ollama server and return the response.
    Expects OLLAMA_URL environment variable (e.g., http://localhost:11434).
    """
    base_url = os.getenv('OLLAMA_URL', 'http://localhost:11434')
    endpoint = f"{base_url}/api/chat"
    payload = {
        'model': model,
        'messages': [{'role': 'user', 'content': prompt}],
        'stream': False
    }
    try:
        resp = requests.post(endpoint, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        # Ollama returns a 'message' dict with 'content'
        return data.get('message', {}).get('content', '')
    except Exception as e:
        raise self.retry(exc=e, countdown=5, max_retries=2)
