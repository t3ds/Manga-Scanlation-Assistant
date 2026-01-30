import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import PageViewer from "../components/PageViewer";
import TextBlockList from "../components/TextBlockList";
import { useSessionStore } from "../hooks/useSessionStore";
import { exportSessionPdf, loadPages } from "../lib/api";

const EditorPage = () => {
  const navigate = useNavigate();
  const {
    sessionId,
    pages,
    currentPageIndex,
    setCurrentPage,
    setPages
  } = useSessionStore();
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [layoutMode, setLayoutMode] = useState(false);
  const [selectedBlockId, setSelectedBlockId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const page = pages[currentPageIndex];

  useEffect(() => {
    setSelectedBlockId(null);
  }, [page?.page_index]);

  useEffect(() => {
    if (!sessionId) {
      navigate("/");
    }
  }, [sessionId, navigate]);

  const refreshPages = async () => {
    if (!sessionId) {
      return;
    }
    setIsRefreshing(true);
    setError(null);
    try {
      const data = await loadPages(sessionId);
      setPages(data.pages);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to refresh session");
    } finally {
      setIsRefreshing(false);
    }
  };

  const downloadPdf = async () => {
    if (!sessionId) {
      return;
    }
    setIsExporting(true);
    setError(null);
    try {
      const blob = await exportSessionPdf(sessionId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${sessionId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export PDF");
    } finally {
      setIsExporting(false);
    }
  };

  if (!page) {
    return (
      <div className="app-shell">
        <p>No pages available. Please upload a PDF first.</p>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header>
        <h1>Editor</h1>
        <p>Adjust translations per block. Changes show on the page preview instantly.</p>
      </header>

      <div className="editor-controls">
        <div className="editor-controls__nav">
          <button type="button" disabled={currentPageIndex === 0} onClick={() => setCurrentPage(Math.max(0, currentPageIndex - 1))}>
            Previous
          </button>
          <span>
            Page {currentPageIndex + 1} / {pages.length}
          </span>
          <button
            type="button"
            disabled={currentPageIndex >= pages.length - 1}
            onClick={() => setCurrentPage(Math.min(pages.length - 1, currentPageIndex + 1))}
          >
            Next
          </button>
        </div>
        <div className="editor-controls__actions">
          <button type="button" onClick={refreshPages} disabled={isRefreshing}>
            {isRefreshing ? "Refreshing..." : "Sync latest"}
          </button>
          <button type="button" onClick={downloadPdf} disabled={isExporting}>
            {isExporting ? "Preparing PDF..." : "Download PDF"}
          </button>
          <button
            type="button"
            onClick={() => setLayoutMode((prev) => !prev)}
            className={layoutMode ? "button--secondary" : undefined}
          >
            {layoutMode ? "Exit layout edit" : "Edit layout"}
          </button>
        </div>
      </div>
      {error && <p className="error-text">{error}</p>}

      <div className="editor-shell">
        <PageViewer
          page={page}
          editable={layoutMode}
          selectedBlockId={selectedBlockId}
          onSelectBlock={setSelectedBlockId}
        />
        <TextBlockList
          page={page}
          selectedBlockId={selectedBlockId}
          onSelectBlock={setSelectedBlockId}
        />
      </div>
    </div>
  );
};

export default EditorPage;
