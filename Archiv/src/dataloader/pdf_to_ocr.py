import os
import numpy as np
from pdf2image import convert_from_path
import pytesseract
from PyPDF2 import PdfReader
import easyocr
from paddleocr import PaddleOCR
import keras_ocr


# Path to the Tesseract executable
pytesseract.pytesseract.tesseract_cmd = '/opt/homebrew/bin/tesseract'

def extract_text_from_pdf(pdf_path, ocr_required=False):
    text = ""
    
    if not ocr_required:
        # Try extracting text from a text-based PDF
        try:
            reader = PdfReader(pdf_path)
            for page in reader.pages:
                text += page.extract_text()
            return text.strip()
        except Exception as e:
            print(f"Text extraction failed for {pdf_path}: {e}")

    # If OCR is required (e.g., for scanned PDFs)
    print("Performing OCR on scanned PDF...")
    images = convert_from_path(pdf_path)  # Convert PDF to image

    reader = easyocr.Reader(['de'])
    # ocr = PaddleOCR()
    # pipeline = keras_ocr.pipeline.Pipeline()

    for image in images:
        # text += 
        # print(pytesseract.image_to_string(image))  # Perform OCR
        # text += 
        text_list = reader.readtext(np.array(image), detail=0)
        result_string = " ".join(text_list)
        text += result_string
        # print(ocr.ocr(image))
        # text += keras_ocr.tools.read('image.jpg')
        # predictions = pipeline.recognize(images)

    # Print the extracted text
    print(text)
    print("-----------------")
    print(result_string)
    return text.strip()
