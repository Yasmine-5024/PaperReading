import fitz  # pymupdf
from typing import List, Dict

def extract_pages(pdf_bytes: bytes) -> List[Dict[str, any]]:
    """
    Extracts text from a PDF file byte stream.
    
    Args:
        pdf_bytes: The raw bytes of the PDF file.
        
    Returns:
        A list of dictionaries, where each dictionary contains:
            - page: The page number (1-indexed).
            - text: The extracted text from that page.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    
    for page_num, page in enumerate(doc):
        text = page.get_text()
        # Basic cleaning could happen here, but we'll keep it raw for now as requested
        pages.append({
            "page": page_num + 1,
            "text": text
        })
        
    return pages

if __name__ == "__main__":
    # Test with a dummy file if needed
    pass
