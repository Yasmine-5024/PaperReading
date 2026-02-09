import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from dotenv import load_dotenv

load_dotenv()

from .graph import app_graph
from .pdf_reader import extract_pages
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from .prompts import GENERATE_FLASHCARDS_PROMPT, GENERATE_SECTION_FLASHCARDS_PROMPT, SUMMARIZE_TEXT_PROMPT

app = FastAPI(title="Paper to Study")

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
UPLOAD_DIR = "sample_pdfs"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

@app.post("/ingest")
async def ingest_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
        
    paper_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{paper_id}.pdf")
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"paper_id": paper_id, "message": "PDF uploaded successfully"}

@app.post("/generate/{paper_id}")
async def generate_notes(paper_id: str):
    file_path = os.path.join(UPLOAD_DIR, f"{paper_id}.pdf")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Paper not found")
        
    # Read PDF bytes
    with open(file_path, "rb") as f:
        pdf_bytes = f.read()
        
    # Define initial state
    initial_state = {
        "paper_id": paper_id,
        "pdf_bytes": pdf_bytes,
        "paper_text": "",
        "sections": {},
        "section_summaries": {},
        "glossary": [],
        "key_claims": [],
        "flashcards": [],
        "quality_report": None,
        "final_markdown": ""
    }
    
    # Run the graph
    # For MVP we run it asynchronously to not block the server loop
    try:
        final_state = await app_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")
        
    # Save output
    markdown_content = final_state.get("final_markdown", "")
    output_path = os.path.join(OUTPUT_DIR, f"{paper_id}.md")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    # Save structured JSON state (for frontend)
    # We need to serialize Pydantic models if they are present
    from fastapi.encoders import jsonable_encoder
    json_path = os.path.join(OUTPUT_DIR, f"{paper_id}.json")
    
    # Clean state for saving (remove bytes)
    state_to_save = final_state.copy()
    if "pdf_bytes" in state_to_save:
        del state_to_save["pdf_bytes"]
        
    with open(json_path, "w", encoding="utf-8") as f:
        import json
        json.dump(jsonable_encoder(state_to_save), f, ensure_ascii=False, indent=2)
        
    return {
        "paper_id": paper_id,
        "status": "completed",
        "output_path": output_path,
        "preview": markdown_content[:500] + "..."
    }

@app.get("/export/{paper_id}")
async def export_notes(paper_id: str):
    output_path = os.path.join(OUTPUT_DIR, f"{paper_id}.md")
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="Notes not found. Run /generate first.")
        
    return FileResponse(output_path, media_type="text/markdown", filename=f"study_notes_{paper_id}.md")

@app.get("/papers/{paper_id}/pdf")
async def get_paper_pdf(paper_id: str):
    file_path = os.path.join(UPLOAD_DIR, f"{paper_id}.pdf")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Paper not found")
    return FileResponse(file_path, media_type="application/pdf", filename=f"{paper_id}.pdf")

@app.get("/papers/{paper_id}/json")
async def get_paper_json(paper_id: str):
    json_path = os.path.join(OUTPUT_DIR, f"{paper_id}.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail="Data not found. Run /generate first.")
    return FileResponse(json_path, media_type="application/json")


from pydantic import BaseModel

class GenerateFlashcardsRequest(BaseModel):
    section_name: str = None

@app.post("/generate_flashcards/{paper_id}")
async def generate_more_flashcards(paper_id: str, request: GenerateFlashcardsRequest):
    # Load existing state to get context
    json_path = os.path.join(OUTPUT_DIR, f"{paper_id}.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail="Paper data not found. Run /generate first.")
        
    import json
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7) # Higher temp for variety
    
    try:
        if request.section_name:
            # Section specific generation
            # We might need to look in 'sections' (raw text) or 'section_summaries'
            # let's try raw sections first if available, else summaries
            section_content = data.get("sections", {}).get(request.section_name)
            if not section_content:
                 section_content = data.get("section_summaries", {}).get(request.section_name)
            
            if not section_content:
                 raise HTTPException(status_code=400, detail="Section not found")
                 
            chain = GENERATE_SECTION_FLASHCARDS_PROMPT | llm | JsonOutputParser()
            new_cards = chain.invoke({
                "section_title": request.section_name,
                "section_content": section_content
            })
            
        else:
            # General generation (surprise me)
            # Use summaries + glossary + claims
            combined_summaries = "\n".join([f"{k}: {v}" for k, v in data.get("section_summaries", {}).items()])
            glossary_text = "\n".join([f"{item['term']}: {item['definition']}" for item in data.get("glossary", [])])
            claims_text = "\n".join(data.get("key_claims", []))
            
            chain = GENERATE_FLASHCARDS_PROMPT | llm | JsonOutputParser()
            new_cards = chain.invoke({
                "summaries": combined_summaries, 
                "glossary": glossary_text, 
                "claims": claims_text
            })
            
        # Update JSON file with new cards
        current_cards = data.get("flashcards", [])
        updated_cards = current_cards + new_cards
        data["flashcards"] = updated_cards
        
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        return {"flashcards": new_cards}
        
    except Exception as e:
        print(f"Error generating flashcards: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class SummarizeTextRequest(BaseModel):
    text: str

@app.post("/summarize_text")
async def summarize_text_endpoint(request: SummarizeTextRequest):
    try:
        if not request.text or len(request.text.strip()) < 5:
             raise HTTPException(status_code=400, detail="Text too short")
             
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.5)
        chain = SUMMARIZE_TEXT_PROMPT | llm | StrOutputParser()
        
        summary = chain.invoke({"text": request.text})
        return {"summary": summary}
    except Exception as e:
        print(f"Error summarizing text: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
