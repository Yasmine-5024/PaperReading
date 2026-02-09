from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from ..schemas import AgentState, Flashcard
from ..prompts import GENERATE_FLASHCARDS_PROMPT

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def generate_flashcards(state: AgentState):
    """
    Generates flashcards.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.get("section_summaries", {}).items()])
    glossary_text = "\n".join([f"{item.term}: {item.definition}" for item in state.get("glossary", [])])
    claims_text = "\n".join(state.get("key_claims", []))
    
    chain = GENERATE_FLASHCARDS_PROMPT | llm | JsonOutputParser()
    flashcards_data = chain.invoke({
        "summaries": combined_summaries, 
        "glossary": glossary_text, 
        "claims": claims_text
    })
    
    flashcards = [Flashcard(**item) for item in flashcards_data]
    
    return {"flashcards": flashcards}
