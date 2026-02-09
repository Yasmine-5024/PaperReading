from typing import List, Dict, Optional
from pydantic import BaseModel, Field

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
    score: int = Field(description="Score out of 10")
    critique: str = Field(description="Critique of the summary")
    needs_retry: bool = Field(description="Whether the summary needs to be retried")
    retry_targets: List[str] = Field(description="List of section names to retry", default_factory=list)

class AgentState(BaseModel):
    paper_id: str
    pdf_bytes: Optional[bytes] = None
    paper_text: str = ""
    sections: Dict[str, str] = Field(default_factory=dict)
    section_summaries: Dict[str, str] = Field(default_factory=dict)
    glossary: List[TermDefinition] = Field(default_factory=list)
    key_claims: List[str] = Field(default_factory=list)
    flashcards: List[Flashcard] = Field(default_factory=list)
    quality_report: Optional[QualityReport] = None
    final_markdown: str = ""
