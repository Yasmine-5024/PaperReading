import re
from typing import Dict, List, Any
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from .schemas import AgentState, SectionSummary, TermDefinition, Flashcard, QualityReport
from .prompts import (
    SUMMARIZE_SECTION_PROMPT,
    BUILD_GLOSSARY_PROMPT,
    FIND_KEY_CLAIMS_PROMPT,
    GENERATE_FLASHCARDS_PROMPT,
    QUALITY_CHECK_PROMPT,
    RETRY_SUMMARIZE_PROMPT
)
from .pdf_reader import extract_pages

# --- Node Implementations ---

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def parse_sections(state: AgentState):
    """
    Parses the raw text into sections based on headers.
    """
    # If we have bytes but no text, extract first
    text = state.paper_text
    if not text and state.pdf_bytes:
        pages = extract_pages(state.pdf_bytes)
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

def summarize_all_sections(state: AgentState):
    """
    Summarizes each section of the paper.
    """
    sections = state.sections
    section_summaries = {}
    
    chain = SUMMARIZE_SECTION_PROMPT | llm | StrOutputParser()
    
    # We could parallelize this, but loop is fine for MVP
    for title, text in sections.items():
        if len(text.strip()) < 50: # Skip very short sections
            continue
            
        summary = chain.invoke({"section_title": title, "section_text": text[:20000]}) # Truncate if too long
        section_summaries[title] = summary
        
    return {"section_summaries": section_summaries}

def build_glossary(state: AgentState):
    """
    Extracts terms and definitions.
    """
    # Combine summaries for context
    combined_text = "\n".join([f"{k}: {v}" for k, v in state.section_summaries.items()])
    
    chain = BUILD_GLOSSARY_PROMPT | llm | JsonOutputParser()
    glossary = chain.invoke({"text": combined_text})
    
    # Ensure it matches schema (list of TermDefinition)
    # JsonOutputParser might return dicts, we cast to objects if needed or keep as dicts
    # The State definition uses Pydantic, so we should return list of dicts that match
    return {"glossary": glossary}

def find_key_claims(state: AgentState):
    """
    Identifies key claims.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.section_summaries.items()])
    
    chain = FIND_KEY_CLAIMS_PROMPT | llm | StrOutputParser()
    claims_text = chain.invoke({"summaries": combined_summaries})
    
    # Parse bullets into list
    claims = [line.strip().lstrip('-•* ') for line in claims_text.split('\n') if line.strip()]
    
    return {"key_claims": claims}

def generate_flashcards(state: AgentState):
    """
    Generates flashcards.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.section_summaries.items()])
    glossary_text = "\n".join([f"{item.term}: {item.definition}" for item in state.glossary])
    claims_text = "\n".join(state.key_claims)
    
    chain = GENERATE_FLASHCARDS_PROMPT | llm | JsonOutputParser()
    flashcards = chain.invoke({
        "summaries": combined_summaries, 
        "glossary": glossary_text, 
        "claims": claims_text
    })
    
    return {"flashcards": flashcards}

def quality_check(state: AgentState):
    """
    Review outputs and flag for retry.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.section_summaries.items()])
    glossary_text = "\n".join([f"{item.term}: {item.definition}" for item in state.glossary])
    
    chain = QUALITY_CHECK_PROMPT | llm | JsonOutputParser()
    report = chain.invoke({
        "summaries": combined_summaries,
        "glossary": glossary_text
    })

    return {"quality_report": report}

def retry_summaries(state: AgentState):
    """
    Retries summarization for flagged sections.
    """
    report = state.quality_report
    sections_to_retry = report.retry_targets
    critique = report.critique
    
    chain = RETRY_SUMMARIZE_PROMPT | llm | StrOutputParser()
    
    updated_summaries = state.section_summaries.copy()
    
    for section_name in sections_to_retry:
        if section_name in state.sections:
            text = state.sections[section_name]
            new_summary = chain.invoke({
                "section_title": section_name,
                "section_text": text[:20000],
                "critique": critique
            })
            updated_summaries[section_name] = new_summary
            
    # Reset retry flag so we don't loop forever
    # In a real system we might decrement a counter
    new_report = state.quality_report.model_copy()
    new_report.needs_retry = False 
    
    return {"section_summaries": updated_summaries, "quality_report": new_report}

def compile_final_markdown(state: AgentState):
    """
    Compiles everything into a Markdown string.
    """
    md = f"# Study Notes: {state.paper_id}\n\n"
    
    md += "## Section Summaries\n\n"
    for title, summary in state.section_summaries.items():
        md += f"### {title}\n{summary}\n\n"
        
    md += "## Key Claims\n\n"
    for claim in state.key_claims:
        md += f"- {claim}\n"
    md += "\n"
    
    md += "## Glossary\n\n"
    for item in state.glossary:
        md += f"**{item.term}**: {item.definition}\n\n"
        
    md += "## Flashcards\n\n"
    for i, card in enumerate(state.flashcards, 1):
        md += f"**Q{i}:** {card.question}\n\n**A{i}:** {card.answer}\n\n---\n\n"
        
    return {"final_markdown": md}

# --- Graph Definition ---

def should_retry(state: AgentState):
    """Conditional edge logic."""
    if state.quality_report and state.quality_report.needs_retry:
        return "retry"
    return "finalize"

workflow = StateGraph(AgentState)

workflow.add_node("parse_sections", parse_sections)
workflow.add_node("summarize_all_sections", summarize_all_sections)
workflow.add_node("build_glossary", build_glossary)
workflow.add_node("find_key_claims", find_key_claims)
workflow.add_node("generate_flashcards", generate_flashcards)
workflow.add_node("quality_check", quality_check)
workflow.add_node("retry_summaries", retry_summaries)
workflow.add_node("compile_final_markdown", compile_final_markdown)

workflow.set_entry_point("parse_sections")

workflow.add_edge("parse_sections", "summarize_all_sections")
workflow.add_edge("summarize_all_sections", "build_glossary")
workflow.add_edge("build_glossary", "find_key_claims")
workflow.add_edge("find_key_claims", "generate_flashcards")
workflow.add_edge("generate_flashcards", "quality_check")

workflow.add_conditional_edges(
    "quality_check",
    should_retry,
    {
        "retry": "retry_summaries",
        "finalize": "compile_final_markdown"
    }
)

workflow.add_edge("retry_summaries", "compile_final_markdown") # Simplified: go straight to finish after 1 retry
workflow.add_edge("compile_final_markdown", END)

app_graph = workflow.compile()
