import { FormEvent, useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useSessionStore } from "../hooks/useSessionStore";
import { loadPages, uploadPdfs } from "../lib/api";

const UploadPage = () => {
  const navigate = useNavigate();
  const [highlight, setHighlight] = useState(false);
  const [files, setFiles] = useState<FileList | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { sessionId, pages, setSession } = useSessionStore();

  const onFiles = useCallback((list: FileList | null) => {
    setFiles(list);
    setError(null);
  }, []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!files || files.length === 0) {
      setError("Please select at least one PDF");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const uploadResponse = await uploadPdfs(files);
      const pagesResponse = await loadPages(uploadResponse.session_id);
      setSession(uploadResponse.session_id, pagesResponse.pages);
      navigate("/editor");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="app-shell">
      <header>
        <h1>Manga Auto Translator</h1>
        <p>
          Upload raw Japanese manga PDFs. We will identify text, produce draft
          translations, and let you refine everything inside the browser.
        </p>
      </header>

      <form className="upload-card" onSubmit={handleSubmit}>
        <label
          htmlFor="pdf-input"
          className={`dropzone ${highlight ? "dropzone--highlight" : ""}`}
          onDragOver={(event) => {
            event.preventDefault();
            setHighlight(true);
          }}
          onDragLeave={(event) => {
            event.preventDefault();
            setHighlight(false);
          }}
          onDrop={(event) => {
            event.preventDefault();
            setHighlight(false);
            if (event.dataTransfer?.files) {
              onFiles(event.dataTransfer.files);
            }
          }}
        >
          <input
            id="pdf-input"
            type="file"
            accept="application/pdf"
            multiple
            onChange={(event) => onFiles(event.target.files)}
            hidden
          />
          <span>
            {files?.length ? `${files.length} file(s) ready` : "Drag & drop PDFs or click to browse"}
          </span>
        </label>

        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Processing..." : "Upload & Translate"}
        </button>
        {error && <p className="error-text">{error}</p>}
      </form>

      {sessionId && pages.length > 0 && (
        <section className="preview-panel">
          <div className="preview-header">
            <div>
              <p className="preview-label">Session</p>
              <code>{sessionId}</code>
            </div>
            <p>{pages.length} page(s) processed</p>
          </div>
          <div className="preview-grid">
            {pages.map((page) => (
              <figure key={page.page_index}>
                <img src={page.image_url} alt={`Page ${page.page_index + 1}`} />
                <figcaption>{page.blocks.length} text block(s)</figcaption>
              </figure>
            ))}
          </div>
        </section>
      )}
    </div>
  );
};

export default UploadPage;
