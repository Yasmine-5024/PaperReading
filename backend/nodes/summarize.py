from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from ..schemas import AgentState, SectionSummary
from ..prompts import SUMMARIZE_SECTION_PROMPT, RETRY_SUMMARIZE_PROMPT

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def summarize_all_sections(state: AgentState):
    """
    Summarizes each section of the paper.
    """
    sections = state.get("sections", {})
    section_summaries = {}
    
    chain = SUMMARIZE_SECTION_PROMPT | llm | StrOutputParser()
    
    # We could parallelize this, but loop is fine for MVP
    for title, text in sections.items():
        if len(text.strip()) < 50: # Skip very short sections
            continue
            
        summary = chain.invoke({"section_title": title, "section_text": text[:20000]}) # Truncate if too long
        section_summaries[title] = summary
        
    return {"section_summaries": section_summaries}

def retry_summaries(state: AgentState):
    """
    Retries summarization for flagged sections.
    """
    report = state.get("quality_report")
    sections_to_retry = report.retry_targets
    critique = report.critique
    
    chain = RETRY_SUMMARIZE_PROMPT | llm | StrOutputParser()
    
    updated_summaries = state.get("section_summaries", {}).copy()
    
    for section_name in sections_to_retry:
        if section_name in state.get("sections", {}):
            text = state["sections"][section_name]
            new_summary = chain.invoke({
                "section_title": section_name,
                "section_text": text[:20000],
                "critique": critique
            })
            updated_summaries[section_name] = new_summary
            
    # Reset retry flag so we don't loop forever
    # In a real system we might decrement a counter
    new_report = state["quality_report"].model_copy()
    new_report.needs_retry = False 
    
    return {"section_summaries": updated_summaries, "quality_report": new_report}
