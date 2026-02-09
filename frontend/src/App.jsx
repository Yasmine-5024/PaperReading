import { useState, useCallback, useEffect } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import PdfViewer from './components/PdfViewer'
import BackgroundNodes from './components/BackgroundNodes'
import Flashcard from './components/Flashcard'
import './App.css'

function App() {
  const [file, setFile] = useState(null)
  const [status, setStatus] = useState('idle') // idle, uploading, processing, complete, error
  const [paperId, setPaperId] = useState(null)
  const [data, setData] = useState(null) // Structured JSON data
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('summaries')

  // Sidebar State
  const [sidebarWidth, setSidebarWidth] = useState(600)
  const [isSidebarVisible, setIsSidebarVisible] = useState(true)
  const [isResizing, setIsResizing] = useState(false)

  // Generation Modal State
  const [isGenModalOpen, setIsGenModalOpen] = useState(false)
  const [genSection, setGenSection] = useState('')
  const [isGeneratingMore, setIsGeneratingMore] = useState(false)

  // Resizing Logic using window listeners
  const resize = useCallback((e) => {
    const newWidth = window.innerWidth - e.clientX
    if (newWidth > 300 && newWidth < window.innerWidth * 0.8) {
      setSidebarWidth(newWidth)
    }
  }, [])

  const stopResizing = useCallback(() => {
    setIsResizing(false)
    window.removeEventListener('mousemove', resize)
    window.removeEventListener('mouseup', stopResizing)
    document.body.style.cursor = 'default'
    document.body.style.userSelect = 'auto' // Re-enable selection
  }, [resize])

  const startResizing = useCallback((e) => {
    setIsResizing(true)
    e.preventDefault()
    window.addEventListener('mousemove', resize)
    window.addEventListener('mouseup', stopResizing)
    document.body.style.cursor = 'col-resize'
    document.body.style.userSelect = 'none' // Disable selection while dragging
  }, [resize, stopResizing])

  // Cleanup if component unmounts while resizing
  useEffect(() => {
    return () => {
      window.removeEventListener('mousemove', resize)
      window.removeEventListener('mouseup', stopResizing)
    }
  }, [resize, stopResizing])

  const handleFileChange = (e) => {
    setFile(e.target.files[0])
    setStatus('idle')
    setError(null)
  }

  const handleUpload = async () => {
    if (!file) return

    setStatus('uploading')
    setError(null)
    const formData = new FormData()
    formData.append('file', file)

    try {
      // 1. Upload
      const uploadRes = await axios.post('http://localhost:8000/ingest', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      const pid = uploadRes.data.paper_id
      setPaperId(pid)
      setStatus('processing')

      // 2. Generate
      await axios.post(`http://localhost:8000/generate/${pid}`)

      // 3. Fetch Structured Data
      const jsonRes = await axios.get(`http://localhost:8000/papers/${pid}/json`)
      setData(jsonRes.data)

      setStatus('complete')

    } catch (err) {
      console.error(err)
      setStatus('error')
      setError(err.response?.data?.detail || err.message || 'An error occurred')
    }
  }

  const handleGenerateMore = async (section = null) => {
    if (!paperId) return
    setIsGeneratingMore(true)
    try {
      const payload = section ? { section_name: section } : {}
      const res = await axios.post(`http://localhost:8000/generate_flashcards/${paperId}`, payload)

      // Append new flashcards
      const newFlashcards = res.data.flashcards
      setData(prev => ({
        ...prev,
        flashcards: [...(prev.flashcards || []), ...newFlashcards]
      }))

      setIsGenModalOpen(false)
      setGenSection('')
    } catch (err) {
      console.error(err)
      alert("Failed to generate more flashcards. " + (err.response?.data?.detail || err.message))
    } finally {
      setIsGeneratingMore(false)
    }
  }


  return (
    <div className="App">
      <header>
        <h1>Paper Notes Agent</h1>
        {status === 'complete' && (
          <button onClick={() => setStatus('idle')}>Upload New Paper</button>
        )}
      </header>

      {status !== 'complete' ? (
        <div className="landing-container">
          <BackgroundNodes />
          <div className="upload-card">
            <h2>Upload a Research Paper</h2>
            <input type="file" accept=".pdf" onChange={handleFileChange} />
            <button onClick={handleUpload} disabled={!file || status === 'uploading' || status === 'processing'}>
              {status === 'uploading' ? 'Uploading...' : status === 'processing' ? 'Generating Notes...' : 'Upload & Generate'}
            </button>

            {status === 'processing' && (
              <div className="processing-indicator">
                <div className="spinner"></div>
                <p>Analyzing paper... This might take a minute.</p>
              </div>
            )}

            {error && <p className="error">{error}</p>}
          </div>
        </div>
      ) : (
        <div
          className="split-view"
        >
          <div className="left-panel" style={{ flex: `0 0 ${isSidebarVisible ? `calc(100% - ${sidebarWidth}px)` : '100%'}` }}>
            <div style={{ position: 'absolute', top: 10, right: 20, zIndex: 100 }}>
              {!isSidebarVisible && (
                <button onClick={() => setIsSidebarVisible(true)} style={{ padding: '5px 10px', fontSize: '0.8rem' }}>
                  Open Notes
                </button>
              )}
            </div>
            <PdfViewer url={`http://localhost:8000/papers/${paperId}/pdf`} />
          </div>

          {
            isSidebarVisible && (
              <>
                <div
                  className="resizer"
                  onMouseDown={startResizing}
                />

                <div className="right-panel" style={{ width: sidebarWidth, flex: 'none' }}>
                  <div className="tabs-header">
                    <div className="tabs">
                      <button className={`tab ${activeTab === 'summaries' ? 'active' : ''}`} onClick={() => setActiveTab('summaries')}>Summaries</button>
                      <button className={`tab ${activeTab === 'claims' ? 'active' : ''}`} onClick={() => setActiveTab('claims')}>Key Claims</button>
                      <button className={`tab ${activeTab === 'glossary' ? 'active' : ''}`} onClick={() => setActiveTab('glossary')}>Glossary</button>
                      <button className={`tab ${activeTab === 'flashcards' ? 'active' : ''}`} onClick={() => setActiveTab('flashcards')}>Flashcards</button>
                    </div>
                    <button className="close-sidebar-btn" onClick={() => setIsSidebarVisible(false)} title="Close Sidebar">×</button>
                  </div>

                  <div className="tab-content">
                    {activeTab === 'summaries' && data.section_summaries && (
                      <div>
                        {Object.entries(data.section_summaries).map(([title, content]) => (
                          <div key={title} className="section-block">
                            <h3>{title}</h3>
                            <ReactMarkdown>{content}</ReactMarkdown>
                          </div>
                        ))}
                      </div>
                    )}

                    {activeTab === 'claims' && data.key_claims && (
                      <div>
                        <h2>Key Claims & Contributions</h2>
                        <ul>
                          {data.key_claims.map((claim, idx) => (
                            <li key={idx}><ReactMarkdown>{claim}</ReactMarkdown></li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {activeTab === 'glossary' && data.glossary && (
                      <div>
                        <h2>Glossary</h2>
                        {data.glossary.map((item, idx) => (
                          <div key={idx} className="glossary-item">
                            <span className="term">{item.term}</span>
                            <span className="def">{item.definition}</span>
                          </div>
                        ))}
                      </div>
                    )}

                    {activeTab === 'flashcards' && data.flashcards && (
                      <div>
                        <div className="flashcards-control">
                          <h2>Flashcards</h2>
                          <div className="flashcards-grid">
                            {data.flashcards.map((card, idx) => (
                              <Flashcard key={idx} question={card.question} answer={card.answer} />
                            ))}
                          </div>

                          <button className="fab-btn" onClick={() => setIsGenModalOpen(true)} title="Generate More Questions">
                            +
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {isGenModalOpen && (
                  <div className="modal-overlay" onClick={() => setIsGenModalOpen(false)}>
                    <div className="modal-content" onClick={e => e.stopPropagation()}>
                      <div className="modal-header">
                        <h3>Generate More Questions</h3>
                        <button className="close-modal-btn" onClick={() => setIsGenModalOpen(false)}>×</button>
                      </div>

                      {isGeneratingMore ? (
                        <div className="processing-indicator">
                          <div className="spinner"></div>
                          <p>Dreaming up new questions...</p>
                        </div>
                      ) : (
                        <div className="modal-options">
                          <button className="modal-option-btn" onClick={() => handleGenerateMore()}>
                            <strong>🎲 Surprise Me</strong>
                            <br />
                            <small>Generate random questions from the whole paper.</small>
                          </button>

                          <div className="modal-section-select">
                            <strong>🎯 Focus on a Section</strong>
                            <select
                              className="section-dropdown"
                              value={genSection}
                              onChange={(e) => setGenSection(e.target.value)}
                            >
                              <option value="">Select a section...</option>
                              {data.section_summaries && Object.keys(data.section_summaries).map(s => (
                                <option key={s} value={s}>{s}</option>
                              ))}
                            </select>
                            <button
                              disabled={!genSection}
                              onClick={() => handleGenerateMore(genSection)}
                            >
                              Generate from Section
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </>
            )
          }
        </div >
      )
      }
    </div >
  )
}

export default App
