from langgraph.graph import StateGraph, END

from .schemas import AgentState
from .nodes.parse_pdf import parse_sections
from .nodes.summarize import summarize_all_sections, retry_summaries
from .nodes.glossary import build_glossary
from .nodes.claims import find_key_claims
from .nodes.flashcards import generate_flashcards
from .nodes.quality_check import quality_check

def compile_final_markdown(state: AgentState):
    """
    Compiles everything into a Markdown string.
    """
    md = f"# Study Notes: {state.get('paper_id')}\n\n"
    
    md += "## Section Summaries\n\n"
    for title, summary in state.get("section_summaries", {}).items():
        md += f"### {title}\n{summary}\n\n"
        
    md += "## Key Claims\n\n"
    for claim in state.get("key_claims", []):
        md += f"- {claim}\n"
    md += "\n"
    
    md += "## Glossary\n\n"
    for item in state.get("glossary", []):
        md += f"**{item.term}**: {item.definition}\n\n"
        
    md += "## Flashcards\n\n"
    for i, card in enumerate(state.get("flashcards", []), 1):
        md += f"**Q{i}:** {card.question}\n\n**A{i}:** {card.answer}\n\n---\n\n"
        
    return {"final_markdown": md}

# --- Graph Definition ---

def should_retry(state: AgentState):
    """Conditional edge logic."""
    report = state.get("quality_report")
    if report and report.needs_retry:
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
