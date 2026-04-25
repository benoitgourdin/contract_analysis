import os
import argparse
from dataloader.dataloader import pdf_loader
from dataloader.vectorizer import vectorize_chunks
from llm.model import llm_query

# Fix for OpenMP-fault
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# Fix for Tokenizers
os.environ["TOKENIZERS_PARALLELISM"] = "false"

#Sets up a command-line interface (CLI) that allows the user to provide a filename as an optional argument for a program called "AIContract" designed to analyze contracts.
parser = argparse.ArgumentParser(
                    prog='AIContract',
                    description='Analyzes given contract')
parser.add_argument('-f', '--filename')
args = parser.parse_args()

chunks = pdf_loader(args.filename)
vector_store = vectorize_chunks(chunks)
response = llm_query(vector_store)

if response is not None:
    print(response["result"])
else:
    print("No valid response received from llm_query.")
