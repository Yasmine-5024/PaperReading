from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from ..schemas import AgentState
from ..prompts import FIND_KEY_CLAIMS_PROMPT

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

def find_key_claims(state: AgentState):
    """
    Identifies key claims.
    """
    combined_summaries = "\n".join([f"{k}: {v}" for k, v in state.get("section_summaries", {}).items()])
    
    chain = FIND_KEY_CLAIMS_PROMPT | llm | StrOutputParser()
    claims_text = chain.invoke({"summaries": combined_summaries})
    
    # Parse bullets into list
    claims = [line.strip().lstrip('-•* ') for line in claims_text.split('\n') if line.strip()]
    
    return {"key_claims": claims}
