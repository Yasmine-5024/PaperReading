# Paper to Study Notes Agent 📚

An intelligent agent that converts PDF research papers into structured study notes, flashcards, and summaries using LangGraph and OpenAI.

## Features
- 📄 **PDF Text Extraction**: Extracts text from uploaded PDFs.
- 🧩 **Section Splitting**: Automatically identifies paper sections (Abstract, Intro, Methods, etc.).
- 📝 **Smart Summaries**: Summarizes each section concisely.
- 📖 **Glossary Generation**: Extracts key terms and definitions.
- 💡 **Flashcards**: Creates Q&A flashcards for studying.
- 🛡️ **Quality Checks**: Self-correcting loop that improves vague summaries.
- 📤 **Markdown Export**: Outputs a clean, formatted Markdown file.

## Architecture
The agent uses a graph-based workflow:
`Ingest -> Parse -> Summarize -> Glossary -> Claims -> Flashcards -> Quality Check -> (Retry if needed) -> Export`

## Usage

### Backend
1. **Run the Server**
   ```bash
   uvicorn backend.app:app --reload
   ```
2. Open Swagger UI at `http://localhost:8000/docs`.

### Frontend
1. **Install Dependencies** (First time only)
   ```bash
   cd frontend
   npm install
   ```
2. **Run the Frontend**
   ```bash
   npm run dev
   ```
3. Open `http://localhost:5173` in your browser.

## Workflow
1. **Upload a Paper**: Use the frontend upload button.
2. **Generate Notes**: The app will automatically process the paper.
3. **Download**: Click "Download Markup" to save your notes.

## Tech Stack
- **Framework**: FastAPI
- **Workflow**: LangGraph & LangChain
- **PDF Engine**: PyMuPDF (fitz)
- **Model**: OpenAI GPT-4o-mini
