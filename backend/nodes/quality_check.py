from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from ..schemas import AgentState, QualityReport
from ..prompts import QUALITY_CHECK_PROMPT

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def quality_check(state: AgentState):
    """
    Review outputs and flag for retry.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.get("section_summaries", {}).items()])
    glossary_text = "\n".join([f"{item.term}: {item.definition}" for item in state.get("glossary", [])])
    
    chain = QUALITY_CHECK_PROMPT | llm | JsonOutputParser()
    report_data = chain.invoke({
        "summaries": combined_summaries,
        "glossary": glossary_text
    })

    report = QualityReport(**report_data)

    return {"quality_report": report}
