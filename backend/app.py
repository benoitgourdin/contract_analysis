from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
# app.py
from localrag import get_relevant_context, ollama_chat
from upload_utils import process_pdf, chunk_text, append_to_vault, overwrite_vault
from fastapi import FastAPI
from fastapi import File, UploadFile, HTTPException
import torch
import ollama
import os
from openai import OpenAI
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from models import Base, User
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from fastapi import Form

# Erstelle alle Tabellen (dies sollte in der Produktionsumgebung ggf. über ein Migrationssystem erfolgen)
Base.metadata.create_all(bind=engine)

app = FastAPI()

# CORS settings to allow requests from Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Globale Variablen:
vault_content = []
user_vaults = {} 
vault_embeddings_tensor = None
EMBED_MODEL = "stanus74/e5-base-sts-en-de"  # Nur für Embeddings
CHAT_MODEL = "llama3.2"
client = OpenAI(base_url="http://localhost:11434/v1", api_key=EMBED_MODEL)


# Passwort-Hashing-Kontext Passwörter zu hashen und zu verifizieren
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# Dependency für die Datenbankverbindung Request eine neue Datenbank-Session und schließt sie nach der Anfrage
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Neues Pydantic-Modell für die Registrierung wird genutzt, um die Daten (Username, E-Mail und Passwort) eines zu registrierenden Benutzers zu validieren
class UserRegister(BaseModel):
    username: str
    email: str
    password: str


class ChatRequest(BaseModel):
    user_input: str


# Sicherheitskonfiguration
SECRET_KEY = "your-secret-key"  # Ersetze dies in Produktion durch einen sicheren Schlüssel!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

# Vergleicht ein Klartextpasswort mit dem in der Datenbank gespeicherten Hash.
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


# Fragt die Datenbank ab, ob ein Benutzer mit dem gegebenen Benutzernamen existiert, und überprüft das Passwort.
def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    if not user or not pwd_context.verify(password, user.hashed_password):
        return None
    return user


# Diese Funktion erstellt ein JWT, in das u. a. das Ablaufdatum eingebettet wird.
def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/register")
def register(user: UserRegister, db: Session = Depends(get_db)):
    # Überprüfe, ob der Benutzername bereits existiert
    existing_user = db.query(User).filter(User.username == user.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    hashed_password = pwd_context.hash(user.password)
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        full_name=user.username  # Anpassen, falls nötig
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {"msg": "User registered successfully"}



@app.get("/users/me")
def read_users_me(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return {"username": username}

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
def upload_pdf(user_id: str = Form(...), pdf_file: UploadFile = File(...)):
    global user_vaults

    if not pdf_file:
        raise HTTPException(status_code=400, detail="No file uploaded.")

    print(f"Received file: {pdf_file.filename}")  # Debugging

    # Read file bytes
    file_bytes = pdf_file.file.read()
    print("Bytes read")
    
    # Extract text (e.g., via OCR)
    try:
        text = process_pdf(file_bytes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {str(e)}")
    print("Text extracted")
    
    # Split text into chunks and update vault file
    chunks = chunk_text(text, chunk_size=1000)
    # Overwrite vault.txt – alternatively, you could generate a unique filename per user
    overwrite_vault(chunks, vault_file="vault.txt")
    
    # Save the new vault content for this user
    vault_content = [chunk + "\n" for chunk in chunks]
    new_embeddings = []
    for chunk in chunks:
        if chunk.strip():
            emb = ollama.embeddings(model=EMBED_MODEL, prompt=chunk)["embedding"]
            new_embeddings.append(emb)
    if new_embeddings:
        vault_embeddings_tensor = torch.tensor(new_embeddings)
    else:
        vault_embeddings_tensor = torch.empty(0)

    # Save the user-specific vault in our global dictionary
    user_vaults[user_id] = {
        "vault_content": vault_content,
        "vault_embeddings_tensor": vault_embeddings_tensor
    }

    return {"response": "PDF erfolgreich hochgeladen und verarbeitet."}




# Man schickt per POST { "user_input": "Hallo, wie ist der Firmenname?" }.
# chat_endpoint ruft ollama_chat(...) auf und schickt das Ergebnis als JSON zurück.




@app.post("/api/chat")
def chat_endpoint(user_id: str, chat_req: ChatRequest):
    global user_vaults

    if user_id not in user_vaults:
        raise HTTPException(status_code=404, detail="Kein Dokument für diesen Benutzer gefunden.")

    vault_content = user_vaults[user_id]["vault_content"]
    vault_embeddings_tensor = user_vaults[user_id]["vault_embeddings_tensor"]

    user_input = chat_req.user_input.strip().lower()
    print(user_input)
    # Process a single chat request without any conversation history
    response = ollama_chat(
    chat_req.user_input,
    vault_embeddings_tensor,
    vault_content,
    CHAT_MODEL
)

    return {"response": response}



