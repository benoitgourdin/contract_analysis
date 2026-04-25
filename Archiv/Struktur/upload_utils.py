import re
import json
import numpy as np
import easyocr
from pdf2image import convert_from_path


def process_pdf(file_bytes: bytes) -> str:
    """
    Nimmt PDF als Bytes entgegen, führt OCR durch und gibt den Text zurück.
    (Die Chunks werden wir später bilden und in vault.txt speichern.)
    """
    # 1) PDF-Seiten in Bilder umwandeln
    #    Da convert_from_path i. d. R. einen Pfad erwartet, müssten wir die Bytes evtl. temporär abspeichern
    #    oder alternative Lösungen verwenden. Einfachheitshalber:
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    images = convert_from_path(tmp_path)

    # 2) OCR-Reader
    ocr_reader = easyocr.Reader(["de"])
    text = ""
    for i, image in enumerate(images):
        image_array = np.array(image)
        ocr_result = ocr_reader.readtext(image_array, detail=0)
        text += " ".join(ocr_result) + " "

    return text


def chunk_text(text: str, chunk_size=1000) -> list:
    """
    Zerschneidet den gegebenen Text in Sätze/Chunks von ~chunk_size Länge.
    Gibt eine Liste mit Chunks zurück.
    """
    text = re.sub(r"\s+", " ", text).strip()

    # Sätze aufteilen
    sentences = re.split(r"(?<=[.!?]) +", text)
    chunks = []
    current_chunk = ""
    for sentence in sentences:
        if len(current_chunk) + len(sentence) + 1 < chunk_size:
            current_chunk += (sentence + " ").strip()
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + " "
    if current_chunk:
        chunks.append(current_chunk)
    return chunks


def overwrite_vault(chunks: list, vault_file="vault.txt"):
    """
    Nimmt eine Liste von Text-Chunks und überschreibt den Inhalt der vault.txt
    mit den neuen Chunks, jeweils auf einer neuen Zeile.
    """
    with open(vault_file, "w", encoding="utf-8") as vf:
        for chunk in chunks:
            vf.write(chunk.strip() + "\n\n")  # Doppelter Zeilenumbruch


def append_to_vault(chunks: list, vault_file="vault.txt"):
    """
    Nimmt eine Liste von Text-Chunks und hängt sie ans Ende der vault.txt an,
    jeweils auf einer neuen Zeile.
    """
    with open(vault_file, "a", encoding="utf-8") as vf:
        for chunk in chunks:
            vf.write(chunk.strip() + "\n\n")  # Doppelter Zeilenumbruch
