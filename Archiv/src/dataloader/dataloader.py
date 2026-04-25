import os
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from dataloader.pdf_to_ocr import extract_text_from_pdf


def pdf_loader(contract_name):
    root_folder = Path(__file__).parents[2]
    my_path = root_folder / os.path.join("data", contract_name)

    is_scanned = True
    extracted_text = extract_text_from_pdf(my_path, ocr_required=is_scanned)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,  # Size of each chunk
        chunk_overlap=50,  # Overlap between chunks to maintain context
    )

    # Split the documents
    chunks = text_splitter.split_text(extracted_text)
    print(f"Created {len(chunks)} chunks")
    return chunks
