from typing import TypedDict, List, Dict, Optional, Any
from pydantic import BaseModel, Field

# --- Schema Definitions ---

class SectionSummary(BaseModel):
    title: str
    summary: str

class TermDefinition(BaseModel):
    term: str
    definition: str

class Flashcard(BaseModel):
    question: str
    answer: str

class QualityReport(BaseModel):
    score: int = 0
    critique: str = ""
    needs_retry: bool = False
    retry_targets: List[str] = []

class AgentState(TypedDict):
    # Initial Inputs
    paper_id: str
    pdf_bytes: Optional[bytes] # Raw PDF content
    paper_text: str # Extracted text
    
    # Intermediate Outputs
    sections: Dict[str, str] # Title -> Content
    section_summaries: Dict[str, str] # Title -> Summary
    glossary: List[TermDefinition]
    key_claims: List[str]
    flashcards: List[Flashcard]
    
    # Quality Control
    quality_report: Optional[QualityReport]
    
    # Final Output
    final_markdown: str
