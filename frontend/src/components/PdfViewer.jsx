import { useState, useEffect, useCallback, useRef } from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import axios from 'axios';

// Import styles for annotations and text layer (optional but good for selection)
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';

// Set up the worker
// Using unpkg is a reliable way to get the worker without complex build config
pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;

export default function PdfViewer({ url }) {
    const [numPages, setNumPages] = useState(null);
    const [scale, setScale] = useState(1.0);
    const [selection, setSelection] = useState(null); // { text, x, y }
    const [isSummarizing, setIsSummarizing] = useState(false);
    const [summary, setSummary] = useState(null);
    const containerRef = useRef(null);

    function onDocumentLoadSuccess({ numPages }) {
        setNumPages(numPages);
    }

    const zoomIn = () => setScale(prev => Math.min(prev + 0.2, 3.0));
    const zoomOut = () => setScale(prev => Math.max(prev - 0.2, 0.5));

    const handleTextSelection = useCallback(() => {
        const sel = window.getSelection();
        const text = sel.toString().trim();

        if (text.length > 5) {
            const range = sel.getRangeAt(0);
            const rect = range.getBoundingClientRect();

            // Calculate position relative to viewport, but we want it near the selection
            setSelection({
                text: text,
                x: rect.left + rect.width / 2,
                y: rect.top - 10 // slightly above
            });
        } else {
            setSelection(null);
        }
    }, []);

    // Clear selection if clicking elsewhere
    useEffect(() => {
        const handleClickOutside = (e) => {
            // If clicking on the popover itself, don't clear
            if (e.target.closest('.selection-popover')) return;
            // If clicking zoom controls, don't clear (optional)
            setSelection(null);
        };

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleSummarize = async () => {
        if (!selection) return;
        setIsSummarizing(true);
        try {
            const res = await axios.post('http://localhost:8000/summarize_text', {
                text: selection.text
            });
            setSummary(res.data.summary);
            setSelection(null); // Close popover
        } catch (err) {
            console.error(err);
            alert("Failed to summarize text.");
        } finally {
            setIsSummarizing(false);
        }
    };

    return (
        <div className="pdf-viewer-container" ref={containerRef}>
            <div className="pdf-viewer-header">
                {/* <div>
                    <strong>PDF Reader</strong>
                </div> */}
                <div className="zoom-controls">
                    <button className="zoom-btn" onClick={zoomOut} title="Zoom Out">-</button>
                    <span>{Math.round(scale * 100)}%</span>
                    <button className="zoom-btn" onClick={zoomIn} title="Zoom In">+</button>
                </div>
            </div>

            <div
                className="pdf-document-wrapper"
                onMouseUp={handleTextSelection}
            >
                <Document
                    file={url}
                    onLoadSuccess={onDocumentLoadSuccess}
                    loading={<div className="spinner"></div>}
                    error={<div className="error">Failed to load PDF.</div>}
                >
                    {Array.from(new Array(numPages), (el, index) => (
                        <Page
                            key={`page_${index + 1}`}
                            pageNumber={index + 1}
                            renderTextLayer={true}
                            renderAnnotationLayer={true}
                            width={600} // Base width
                            scale={scale}
                            className="pdf-page"
                        />
                    ))}
                </Document>
            </div>

            {/* Selection Popover */}
            {selection && (
                <div
                    className="selection-popover"
                    style={{
                        left: selection.x,
                        top: selection.y,
                        transform: 'translate(-50%, -100%)'
                    }}
                >
                    <button className="summarize-btn" onClick={handleSummarize}>
                        ✨ Explain
                    </button>
                </div>
            )}

            {/* Loading Overlay for Summary */}
            {isSummarizing && (
                <div className="modal-overlay">
                    <div className="spinner"></div>
                </div>
            )}

            {/* Result Modal */}
            {summary && (
                <div className="modal-overlay" onClick={() => setSummary(null)}>
                    <div className="summary-result-modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h3>🤖 Explanation</h3>
                            <button className="close-modal-btn" onClick={() => setSummary(null)}>×</button>
                        </div>
                        <p style={{ lineHeight: '1.6' }}>{summary}</p>
                    </div>
                </div>
            )}
        </div>
    );
}
