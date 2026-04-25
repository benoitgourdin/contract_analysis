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


# Function to open a file and return its contents as a string
def open_file(filepath):
    with open(filepath, "r", encoding="utf-8") as infile:
        return infile.read()


# Function to get relevant context from the vault based on user input
def get_relevant_context(rewritten_input, vault_embeddings, vault_content, top_k=7):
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
    return relevant_context


def rewrite_query(user_input_json, conversation_history, ollama_model):
    user_input = json.loads(user_input_json)["Query"]
    context = "\n".join(
        [f"{msg['role']}: {msg['content']}" for msg in conversation_history[-2:]]
    )
    prompt = f"""Schreibe die folgende Anfrage um, indem du relevanten Kontext aus dem Gesprächsverlauf einbeziehst.
        Die umgeschriebene Anfrage sollte:

        Die Kernabsicht und Bedeutung der ursprünglichen Anfrage beibehalten
        Die Anfrage erweitern und klären, um sie spezifischer und informativer für das Abrufen des relevanten Kontexts zu machen
        Vermeiden, neue Themen oder Anfragen einzuführen, die von der ursprünglichen Anfrage abweichen
        AUF KEINEN FALL die ursprüngliche Anfrage beantworten, sondern sich ausschließlich auf die Umformulierung und Erweiterung konzentrieren
        Gib NUR den umgeschriebenen Anfragetext zurück, ohne zusätzliche Formatierungen oder Erklärungen.

        Text vom geladenen Vertrag:
        {context}

        Ursprüngliche Anfrage: [{user_input}]

        Umgeschriebene Anfrage:
    """
    response = client.chat.completions.create(
        model=ollama_model,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=200,
        n=1,
        temperature=0.1,
    )
    rewritten_query = response.choices[0].message.content.strip()
    return json.dumps({"Umgeschriebene Anfrage:": rewritten_query})


def ollama_chat(
    user_input,
    system_message,
    vault_embeddings,
    vault_content,
    ollama_model,
    conversation_history,
):
    conversation_history.append({"role": "user", "content": user_input})

    # if len(conversation_history) > 1:
    #     query_json = {"Query": user_input, "Umgeschriebene Anfrage:": ""}
    #     rewritten_query_json = rewrite_query(
    #         json.dumps(query_json), conversation_history, ollama_model
    #     )
    #     rewritten_query_data = json.loads(rewritten_query_json)
    #     rewritten_query = rewritten_query_data["Umgeschriebene Anfrage:"]
    #     print(PINK + "Ursprüngliche Anfrage: " + user_input + RESET_COLOR)
    #     print(PINK + "Umgeschriebene Anfrage:: " + rewritten_query + RESET_COLOR)
    # else:
    #     rewritten_query = user_input

    rewritten_query = user_input

    relevant_context = get_relevant_context(
        rewritten_query, vault_embeddings, vault_content
    )
    if relevant_context:
        context_str = "\n".join(relevant_context)
        print(
            "context hidden for better visibility. To show uncomment line 107ff in localrag.py"
        )
        # print("Context Pulled from Documents: \n\n" + CYAN + context_str + RESET_COLOR)
    else:
        print(CYAN + "No relevant context found." + RESET_COLOR)

    user_input_with_context = user_input
    if relevant_context:
        user_input_with_context = user_input + "\n\nRelevant Context:\n" + context_str

    conversation_history[-1]["content"] = user_input_with_context

    messages = [{"role": "system", "content": system_message}, *conversation_history]

    response = client.chat.completions.create(
        model=ollama_model,
        messages=messages,
        max_tokens=2000,
    )

    conversation_history.append(
        {"role": "assistant", "content": response.choices[0].message.content}
    )

    return response.choices[0].message.content



def generate_summary(vault_embeddings, vault_content, ollama_model, client):
    # Liste der Fragen für die Zusammenfassung
    questions = [
        "Wie lautet der Name der Gesellschaft, der im Gesellschaftsvertrag angegeben ist?",
        "Wo befinden sich der Rechts- und Verwaltungssitz der Gesellschaft?",
        "Was ist der Zweck und Gegenstand des Unternehmens? Welche Tätigkeiten und Branchen umfasst die Gesellschaft?",
        "Welche Rechtsform hat die Gesellschaft (z. B. GmbH, AG, OHG)?",
        "Wie hoch ist das Stammkapital der Gesellschaft?",
        "Wie viele Geschäftsanteile hält jeder Gesellschafter, und welchen Nennbetrag hat jede Einlage?",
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
        "Wer übernimmt die Liquidation der Gesellschaft nach deren Auflösung?"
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
        Beantworte jede Frage basierend auf dem gegebenen Kontext mit einem Satz.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Niemals auf Englisch antworten.
        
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





# Du kannst den gesamten argparse-Abschnitt sowie die while True:-Schleife aus localrag.py entfernen, 
# wenn du das Skript nicht mehr über die Konsole, sondern ausschließlich als Webanwendung (FastAPI/Uvicorn) betreiben möchtest. 
# Stattdessen lädst du vault.txt und erzeugst die Embeddings einmalig im startup_event deiner FastAPI-App, während Anfragen über HTTP-Endpunkte laufen und nicht mehr über das Terminal.


# # Parse command-line arguments
# print(NEON_GREEN + "Parsing command-line arguments..." + RESET_COLOR)
# parser = argparse.ArgumentParser(description="Ollama Chat")
# parser.add_argument(
#     "--model", default="llama3", help="Ollama model to use (default: llama3)"
# )
# args = parser.parse_args()

# # Configuration for the Ollama API client
# print(NEON_GREEN + "Initializing Ollama API client..." + RESET_COLOR)
client = OpenAI(base_url="http://localhost:11434/v1", api_key=MODEL)

# # Load the vault content
# print(NEON_GREEN + "Loading vault content..." + RESET_COLOR)
# vault_content = []
# if os.path.exists("vault.txt"):
#     with open("vault.txt", "r", encoding="utf-8") as vault_file:
#         vault_content = vault_file.readlines()

# # Generate embeddings for the vault content using Ollama
# print(NEON_GREEN + "Generating embeddings for the vault content..." + RESET_COLOR)
# vault_embeddings = []
# for content in vault_content:
#     response = ollama.embeddings(model=MODEL, prompt=content)
#     vault_embeddings.append(response["embedding"])

# # Convert to tensor and print embeddings
# print("Converting embeddings to tensor...")
# vault_embeddings_tensor = torch.tensor(vault_embeddings)
# print("Embeddings for each line in the vault:")
# print(vault_embeddings_tensor)

# # Conversation loop
# print("Starting conversation loop...")
# conversation_history = []
# system_message = """
# Du bist ein Experte auf dem Gebiet der Gesellschaftsverträge von deutschen Firmen und extrahierst die wichtigsten Informationen eines gegeben Vertrags. 
# Bringe auch zusätzliche relevante Informationen für die Benutzeranfrage von außerhalb des gegebenen Kontexts ein - markiere dies als externen Kontext. 
# WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Niemals auf Englisch antworten.
# """

# while True:
#     user_input = input(
#         YELLOW
#         + "Bitte präzisieren Sie, welche spezifischen Informationen oder Aspekte des Gesellschaftervertrags Sie genauer erörtert haben möchten (Gebe 'zusammenfassung' für eine Zusammenfassung oder 'quit' ein, um den Vorgang zu beenden): "
#         + RESET_COLOR
#     )
#     if user_input.lower() == "quit":
#         break

#     elif user_input.lower() == "zusammenfassung":
#         # Generiere eine Zusammenfassung basierend auf den Vault-Inhalten
#         summary = generate_summary(vault_embeddings_tensor, vault_content, args.model, client)
#         print(NEON_GREEN + "Zusammenfassung: \n\n" + summary + RESET_COLOR)


#     response = ollama_chat(
#         user_input,
#         system_message,
#         vault_embeddings_tensor,
#         vault_content,
#         args.model,
#         conversation_history,
#     )
#     print(NEON_GREEN + "Response: \n\n" + response + RESET_COLOR)
