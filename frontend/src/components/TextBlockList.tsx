import { useEffect, useState } from "react";

import { useSessionStore } from "../hooks/useSessionStore";
import {
  createBlock,
  deleteBlock,
  regenerateBlock,
  updateBlockTranslation
} from "../lib/api";
import type { PagePayload } from "../lib/types";

interface Props {
  page: PagePayload;
  selectedBlockId?: string | null;
  onSelectBlock?: (blockId: string | null) => void;
}

const DEFAULT_BLOCK: [number, number, number, number] = [20, 20, 180, 80];

const TextBlockList = ({ page, selectedBlockId, onSelectBlock }: Props) => {
  const sessionId = useSessionStore((state) => state.sessionId);
  const updateBlockInStore = useSessionStore((state) => state.updateBlock);
  const addBlockToStore = useSessionStore((state) => state.addBlock);
  const removeBlockFromStore = useSessionStore((state) => state.removeBlock);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [busyBlock, setBusyBlock] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isAdding, setIsAdding] = useState(false);

  useEffect(() => {
    const nextDrafts: Record<string, string> = {};
    page.blocks.forEach((block) => {
      nextDrafts[block.block_id] = block.translated_text;
    });
    setDrafts(nextDrafts);
  }, [page.page_index, page.blocks]);

  const handleRegenerate = async (blockId: string) => {
    if (!sessionId) {
      return;
    }
    setBusyBlock(blockId);
    setError(null);
    try {
      const updated = await regenerateBlock({
        session_id: sessionId,
        page_index: page.page_index,
        block_id: blockId
      });
      updateBlockInStore(page.page_index, updated);
      setDrafts((prev) => ({ ...prev, [blockId]: updated.translated_text }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to regenerate");
    } finally {
      setBusyBlock(null);
    }
  };

  const handleSave = async (blockId: string) => {
    if (!sessionId) {
      return;
    }
    setBusyBlock(blockId);
    setError(null);
    try {
      const updated = await updateBlockTranslation({
        session_id: sessionId,
        page_index: page.page_index,
        block_id: blockId,
        translated_text: drafts[blockId] ?? ""
      });
      updateBlockInStore(page.page_index, updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save block");
    } finally {
      setBusyBlock(null);
    }
  };

  const handleCreateBlock = async () => {
    if (!sessionId) {
      return;
    }
    setIsAdding(true);
    setError(null);
    try {
      const newBlock = await createBlock({
        session_id: sessionId,
        page_index: page.page_index,
        bbox: DEFAULT_BLOCK
      });
      addBlockToStore(page.page_index, newBlock);
      setDrafts((prev) => ({ ...prev, [newBlock.block_id]: newBlock.translated_text }));
      onSelectBlock?.(newBlock.block_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add block");
    } finally {
      setIsAdding(false);
    }
  };

  const handleDeleteBlock = async (blockId: string) => {
    if (!sessionId) {
      return;
    }
    setBusyBlock(blockId);
    setError(null);
    try {
      await deleteBlock({
        session_id: sessionId,
        page_index: page.page_index,
        block_id: blockId
      });
      removeBlockFromStore(page.page_index, blockId);
      setDrafts((prev) => {
        const { [blockId]: _removed, ...rest } = prev;
        return rest;
      });
      if (selectedBlockId === blockId) {
        onSelectBlock?.(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete block");
    } finally {
      setBusyBlock(null);
    }
  };

  return (
    <div className="editor-panel">
      <div className="block-panel__header">
        <h2>Text Blocks</h2>
        <button type="button" onClick={handleCreateBlock} disabled={isAdding}>
          {isAdding ? "Adding..." : "Add block"}
        </button>
      </div>
      {error && <p className="error-text">{error}</p>}
      {page.blocks.map((block, index) => (
        <div
          key={block.block_id}
          className={`block-card ${
            selectedBlockId === block.block_id ? "block-card--selected" : ""
          }`}
          onClick={() => onSelectBlock?.(block.block_id)}
        >
          <small>Block {index + 1}</small>
          <p className="block-card__meta">
            bbox: [{block.bbox.join(", ")}]
          </p>
          <p>{block.original_text || "(OCR empty)"}</p>
          <textarea
            value={drafts[block.block_id] ?? ""}
            onChange={(event) =>
              setDrafts((prev) => ({ ...prev, [block.block_id]: event.target.value }))
            }
            onFocus={() => onSelectBlock?.(block.block_id)}
            placeholder="Enter translated text"
          />
          <div className="block-card__actions">
            <button type="button" onClick={() => handleRegenerate(block.block_id)} disabled={busyBlock === block.block_id}>
              {busyBlock === block.block_id ? "Regenerating..." : "AI rewrite"}
            </button>
            <button type="button" onClick={() => handleSave(block.block_id)} disabled={busyBlock === block.block_id}>
              {busyBlock === block.block_id ? "Saving..." : "Apply"}
            </button>
            <button type="button" onClick={() => handleDeleteBlock(block.block_id)} disabled={busyBlock === block.block_id}>
              {busyBlock === block.block_id ? "Removing..." : "Delete"}
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};

export default TextBlockList;
