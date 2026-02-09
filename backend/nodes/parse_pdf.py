import re
from ..schemas import AgentState
from ..pdf.reader import extract_pages

def parse_sections(state: AgentState):
    """
    Parses the raw text into sections based on headers.
    """
    # If we have bytes but no text, extract first
    text = state.get("paper_text", "")
    if not text and state.get("pdf_bytes"):
        pages = extract_pages(state["pdf_bytes"])
        text = "\n".join([p["text"] for p in pages])
    
    # Simple regex based splitting (Dumb but working)
    # Common headers in papers
    headers = [
        "Abstract", "Introduction", "Related Work", "Background", 
        "Method", "Methods", "Experiment", "Experiments", "Results", 
        "Discussion", "Conclusion", "References", "Bibliography"
    ]
    
    # Create a pattern that matches these headers case-insensitively, 
    # possibly preceded by numbers (e.g., "1. Introduction")
    pattern = r'(?i)^(?:\d+\.?\s*)?(' + '|'.join(headers) + r')\s*$'
    
    lines = text.split('\n')
    sections = {}
    current_section = "Title/Abstract (Implicit)"
    current_content = []
    
    for line in lines:
        match = re.match(pattern, line.strip())
        if match:
            # Save previous section
            if current_content:
                sections[current_section] = "\n".join(current_content)
            
            # Start new section
            current_section = match.group(1).title() # Normalize keys
            current_content = []
        else:
            current_content.append(line)
            
    # Save last section
    if current_content:
        sections[current_section] = "\n".join(current_content)
        
    return {"paper_text": text, "sections": sections}
