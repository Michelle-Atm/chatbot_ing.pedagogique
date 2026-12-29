import json
import urllib.request

def demander(question):
    corps = json.dumps({
        "model": "qwen3:4b",
        "messages": [
            {"role": "system", "content": "Tu es Utbot, conseiller UE de l'UTBM. Réponds en français, en 3 à 5 phrases maximum."},
            {"role": "user", "content": question},
        ],
        "stream": False,
        "think": False,
        "options": {"num_predict": 300},
    }).encode()
    req = urllib.request.Request("http://localhost:11434/api/chat", data=corps,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as rep:
        return json.load(rep)["message"]["content"]