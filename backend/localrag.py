import torch
import ollama
import os
from openai import OpenAI
import argparse
import json

# ANSI escape codes for colors
PINK = "\033[95m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
NEON_GREEN = "\033[92m"
RESET_COLOR = "\033[0m"

MODEL = "stanus74/e5-base-sts-en-de"  # sroecker/sauerkrautlm-7b-hero"
client = OpenAI(base_url="http://localhost:11434/v1", api_key=MODEL)

# Function to open a file and return its contents as a string
def open_file(filepath):
    with open(filepath, "r", encoding="utf-8") as infile:
        return infile.read()


# Function to get relevant context from the vault based on user input
def get_relevant_context(rewritten_input, vault_embeddings, vault_content, top_k=10):
    if vault_embeddings.nelement() == 0:  # Check if the tensor has any elements
        return []
    # Encode the rewritten input
    input_embedding = ollama.embeddings(model=MODEL, prompt=rewritten_input)[
        "embedding"
    ]
    # Compute cosine similarity between the input and vault embeddings
    cos_scores = torch.cosine_similarity(
        torch.tensor(input_embedding).unsqueeze(0), vault_embeddings
    )
    # Adjust top_k if it's greater than the number of available scores
    top_k = min(top_k, len(cos_scores))
    # Sort the scores and get the top-k indices
    top_indices = torch.topk(cos_scores, k=top_k)[1].tolist()
    # Get the corresponding context from the vault
    relevant_context = [vault_content[idx].strip() for idx in top_indices]
    print(relevant_context)
    return relevant_context

def ollama_chat(user_input, vault_embeddings, vault_content, ollama_model):
    # No conversation history is stored; each request is independent.
    relevant_context = get_relevant_context(user_input, vault_embeddings, vault_content)
    if relevant_context:
        context_str = "\n".join(relevant_context)
        print("Context hidden for better visibility. To show uncomment the print statement.")
        # print("Context Pulled from Documents:\n" + CYAN + context_str + RESET_COLOR)
    else:
        print(CYAN + "No relevant context found." + RESET_COLOR)

    user_input_with_context = user_input
    if relevant_context:
        user_input_with_context = user_input + "\n\nRelevant Context:\n" + context_str

    messages = [
        {"role": "user", "content": user_input_with_context},
    ]

    response = client.chat.completions.create(
        model=ollama_model,
        messages=messages,
        max_tokens=500,
    )

    return response.choices[0].message.content




def generate_summary(vault_embeddings, vault_content, ollama_model, client):
    # Liste der Fragen für die Zusammenfassung
    questions = [
        "Ist die Gesellschaft auf unbestimmte Zeit gegründet, oder gibt es eine zeitliche Begrenzung?",
        "Können Geschäftsführer die Gesellschaft einzeln oder nur gemeinsam vertreten? Welche Beschlüsse benötigen die Zustimmung der Gesellschafter?",
        "Welche Geschäfte benötigen laut Gesellschaftsvertrag die Zustimmung der Gesellschafterversammlung, da sie über den gewöhnlichen Geschäftsbetrieb hinausgehen?",
        "Wie werden Gewinne und Verluste auf die Gesellschafter verteilt? Gibt es Abweichungen von der Verteilung nach Geschäftsanteilen?",
        "Wer kann eine Gesellschafterversammlung einberufen, und wie wird diese einberufen?",
        "Welche Bedingungen gelten für das Ausscheiden eines Gesellschafters?",
        "Was passiert mit den Geschäftsanteilen im Falle von Tod, Insolvenz oder Austritt eines Gesellschafters?",
        "Wie wird das Stimmrecht in der Gesellschafterversammlung verteilt?",
        "Wie werden Beschlüsse in der Gesellschafterversammlung gefasst und welche Mehrheiten sind erforderlich?",
        "Welche Zustimmung ist für die Abtretung von Geschäftsanteilen erforderlich?",
        "Was muss geschehen, wenn ein Gesellschafter beabsichtigt, seine Geschäftsanteile zu veräußern?",
        "Mit welcher Frist und zu welchem Zeitpunkt können Gesellschafter kündigen?",
        "Wie erfolgt die Abfindung bei Ausscheiden eines Gesellschafters?",
        "Wie kann die Gesellschaft aufgelöst werden?",
        "Wer übernimmt die Liquidation der Gesellschaft nach deren Auflösung?",
    ]

    # Variable für die endgültige Zusammenfassung
    full_summary = "### Zusammenfassung:\n\n"

    for question in questions:
        # Abrufen des relevanten Kontexts für jede Frage
        relevant_context = "\n".join(
            get_relevant_context(question, vault_embeddings, vault_content)
        )

        # Prompt für das Modell
        prompt = f"""
        Beantworte jede Frage basierend auf dem gegebenen Kontext mit einem Satz. WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Niemals auf Englisch antworten.
        
        Frage: {question}
        Kontext:
        {relevant_context}

        Antwort (kurz und präzise):
        """

        try:
            # Modellanfrage
            response = client.chat.completions.create(
                model=ollama_model,
                messages=[{"role": "system", "content": prompt}],
                max_tokens=500,
                temperature=0.2,
            )

            # Antwort extrahieren
            answer = response.choices[0].message.content.strip()

            # Hinzufügen der Antwort zur Zusammenfassung
            full_summary += f"**{question}**\n{answer}\n\n"

        except Exception as e:
            print(f"Fehler beim Beantworten der Frage '{question}': {e}")
            full_summary += f"**{question}**\nFehler beim Abrufen der Antwort.\n\n"

    return full_summary