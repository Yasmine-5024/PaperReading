from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from ..schemas import AgentState, TermDefinition
from ..prompts import BUILD_GLOSSARY_PROMPT

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def build_glossary(state: AgentState):
    """
    Extracts terms and definitions.
    """
    # Combine summaries for context
    combined_text = "\n".join([f"{k}: {v}" for k, v in state.get("section_summaries", {}).items()])
    
    chain = BUILD_GLOSSARY_PROMPT | llm | JsonOutputParser()
    glossary_data = chain.invoke({"text": combined_text})
    
    # Ensure it matches schema (list of TermDefinition)
    # JsonOutputParser might return dicts, we cast to objects if needed or keep as dicts
    # The State definition uses Pydantic, so we should return list of dicts that match
    # Assuming glossary_data is list of dicts
    glossary = [TermDefinition(**item) for item in glossary_data]
    
    return {"glossary": glossary}
