from django.shortcuts import render
from .ollama import demander

def chat(request):
    question = reponse = None
    if request.method == "POST":
        question = request.POST.get("message", "").strip()
        try:
            reponse = demander(question)
        except OSError as erreur:
            reponse = f"Utbot est indisponible : {erreur}"
    return render(request, "chat/chat.html", {"question": question, "reponse": reponse})