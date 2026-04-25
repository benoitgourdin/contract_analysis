# app.py
from localrag import get_relevant_context, ollama_chat, generate_summary
from upload_utils import process_pdf, chunk_text, append_to_vault, overwrite_vault
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI
from fastapi import Body
from fastapi import File, UploadFile, HTTPException
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import torch
import ollama
import os
from pydantic import BaseModel
from typing import List
from openai import OpenAI

# Globale Variablen:
vault_content = []
vault_embeddings_tensor = None
EMBED_MODEL = "stanus74/e5-base-sts-en-de"  # Nur für Embeddings
CHAT_MODEL = "llama3"
client = OpenAI(base_url="http://localhost:11434/v1", api_key=EMBED_MODEL)


app = FastAPI()

# Mount the static directory
app.mount("/static", StaticFiles(directory="static"), name="static")


# Ordner "templates" registrieren
# templates = Jinja2Templates(directory="templates"): Sagt FastAPI, wo die HTML-Dateien liegen.
# TemplateResponse("index.html", { ... }): Rendert die Datei index.html und übergibt Variablen an das Template (z. B. title, heading).

templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
def serve_index(request: Request):
    """
    Rendert die index.html aus dem templates-Ordner
    und übergibt ein paar Beispiel-Variablen an das Template.
    """
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Vertragsanalysetool", "heading": "Vertragsanalyse"},
    )


@app.get("/")
def hello_world():
    return {"message": "Hello, this is our RAG app!"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)


@app.on_event("startup")
def startup_event():
    global vault_content, vault_embeddings_tensor, client

    # 1) Client init
    client = OpenAI(base_url="http://localhost:11434/v1", api_key=EMBED_MODEL)

    # 2) vault.txt laden
    if os.path.exists("vault.txt"):
        with open("vault.txt", "r", encoding="utf-8") as f:
            vault_content = f.readlines()
    else:
        vault_content = []

    # 3) Embeddings:
    if len(vault_content) > 0:
        vault_embeddings = []
        for line in vault_content:
            response = ollama.embeddings(model=EMBED_MODEL, prompt=line)
            vault_embeddings.append(response["embedding"])
        vault_embeddings_tensor = torch.tensor(vault_embeddings)
    else:
        vault_embeddings_tensor = torch.empty(0)


@app.post("/upload-pdf")
def upload_pdf(pdf_file: UploadFile = File(...)):
    global vault_content, vault_embeddings_tensor, conversation_history

    if pdf_file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Nur PDF-Dateien sind erlaubt.")

    # 1) Datei in Bytes lesen
    file_bytes = pdf_file.file.read()
    print("bytes gelesen")
    # 2) OCR + Text extrahieren
    try:
        text = process_pdf(file_bytes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR fehlgeschlagen: {str(e)}")
    print("Text extrahiert")
    # 3) In Chunks zerteilen und an vault anhängen
    chunks = chunk_text(text, chunk_size=1000)
    # append_to_vault(chunks, vault_file="vault.txt")
    overwrite_vault(chunks, vault_file="vault.txt")

    # 4) vault_content und Embeddings aktualisieren
    vault_content.extend(
        [chunk + "\n" for chunk in chunks]
    )  # \n weil wir ja Zeilen formten
    new_embeddings = []
    for chunk in chunks:
        if chunk.strip():
            emb = ollama.embeddings(model=EMBED_MODEL, prompt=chunk)["embedding"]
            new_embeddings.append(emb)

    if new_embeddings:
        new_tensor = torch.tensor(new_embeddings)
        if vault_embeddings_tensor.nelement() == 0:
            vault_embeddings_tensor = new_tensor
        else:
            vault_embeddings_tensor = torch.cat(
                [vault_embeddings_tensor, new_tensor], dim=0
            )

    return {"message": "PDF erfolgreich hochgeladen und verarbeitet."}


# Man schickt per POST { "user_input": "Hallo, wie ist der Firmenname?" }.
# chat_endpoint ruft ollama_chat(...) auf und schickt das Ergebnis als JSON zurück.
# Ist der Input zusammenfassung, wird stattdessen generate_summary aufgerufen.
conversation_history = []
system_message = """
Du bist ein Experte auf dem Gebiet ...
WICHTIG: Du kommunizierst ausschließlich auf Deutsch!
"""


class ChatRequest(BaseModel):
    user_input: str


@app.post("/chat")
def chat_endpoint(chat_req: ChatRequest):
    global conversation_history, vault_embeddings_tensor, vault_content

    user_input = chat_req.user_input.strip().lower()
    if user_input == "zusammenfassung":
        result = generate_summary(
            vault_embeddings_tensor, vault_content, CHAT_MODEL, client
        )
        return {"response": result}

    # Ansonsten normaler Chat
    response = ollama_chat(
        chat_req.user_input,
        system_message,
        vault_embeddings_tensor,
        vault_content,
        CHAT_MODEL,
        conversation_history,
    )
    return {"response": response}


@app.post("/forget_history")
def forget_history():
    global conversation_history
    conversation_history.clear()
    return {"response": "Verlauf gelöscht"}
