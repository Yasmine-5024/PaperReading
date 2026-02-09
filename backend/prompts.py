from langchain_core.prompts import ChatPromptTemplate

# 1. Summarize Section
SUMMARIZE_SECTION_PROMPT = ChatPromptTemplate.from_template(
    """You are an expert research assistant. Summarize the following section of a paper.
    
    Section Title: {section_title}
    Section Text:
    {section_text}
    
    Output a concise summary in bullet points (5-10 bullets).
    Do not hallucinate. If the text is empty or meaningless, say "No content."
    """
)

# 2. Build Glossary
BUILD_GLOSSARY_PROMPT = ChatPromptTemplate.from_template(
    """Read the following text (from a research paper) and extract the top 10-20 technical terms.
    Provide a short definition for each term based on the context.
    
    Text:
    {text}
    
    Return a list of JSON objects with 'term' and 'definition'.
    Output ONLY valid JSON. Do not include markdown formatting like ```json ... ```.
    """
)

# 3. Find Key Claims
FIND_KEY_CLAIMS_PROMPT = ChatPromptTemplate.from_template(
    """Identify the key claims and contributions of this paper based on the summaries.
    Focus on the Results and Discussion sections if available.
    
    Summaries:
    {summaries}
    
    Output a list of 5-10 key claims as bullet points. 
    """
)

# 4. Generate Flashcards
GENERATE_FLASHCARDS_PROMPT = ChatPromptTemplate.from_template(
    """Create 10 flashcards to help a student learn the material in this paper.
    Use the following summaries, glossary, and key claims.
    
    Summaries: {summaries}
    Glossary: {glossary}
    Claims: {claims}
    
    Return a list of JSON objects with 'question' and 'answer'.
    Output ONLY valid JSON. Do not include markdown formatting like ```json ... ```.
    """
)

# 4b. Generate Flashcards (Section)
GENERATE_SECTION_FLASHCARDS_PROMPT = ChatPromptTemplate.from_template(
    """Create 5 NEW flashcards to help a student learn the material in this specific section of a paper.
    
    Section Title: {section_title}
    Section Content: {section_content}
    
    Return a list of JSON objects with 'question' and 'answer'.
    Output ONLY valid JSON. Do not include markdown formatting like ```json ... ```.
    """
)

# 5. Quality Check
QUALITY_CHECK_PROMPT = ChatPromptTemplate.from_template(
    """Review the following generated study notes for a research paper.
    Check for:
    1. Vague summaries
    2. Missing critical results (if 'Results' section exists)
    3. Generic glossary terms
    
    Summaries:
    {summaries}
    
    Glossary:
    {glossary}
    
    Provide a quality score (1-10), a critique, and determination if a retry is needed.
    If retry is needed, list the SPECIFIC section names that need re-summarizing.
    
    Return JSON with:
    - score (int)
    - critique (str)
    - needs_retry (bool)
    - retry_targets (list of strings)
    
    Output ONLY valid JSON. Do not include markdown formatting like ```json ... ```.
    """
)

RETRY_SUMMARIZE_PROMPT = ChatPromptTemplate.from_template(
    """You are re-summarizing a section because the previous summary was too vague or missed details.
    
    Section: {section_title}
    Text: {section_text}
    
    Critique: {critique}
    
    Please provide a more specific, detailed summary with numbers and concrete evidence where possible.
    """
)

# 6. Summarize Selected Text
SUMMARIZE_TEXT_PROMPT = ChatPromptTemplate.from_template(
    """You are a helpful research assistant. A user has selected the following text from a paper and wants an explanation/summary.
    
    Selected Text:
    {text}
    
    Provide a concise explanation or summary of this text in plain English. 
    If the text is a fragment, try to explain what it likely means in a research context.
    Keep it under 3-4 sentences.
    """
)
