import { useEffect, useRef, useState } from "react";
import { Rnd } from "react-rnd";

import { useSessionStore } from "../hooks/useSessionStore";
import { updateBlockGeometry } from "../lib/api";
import type { BoundingBox, PagePayload } from "../lib/types";

interface Props {
  page: PagePayload;
  editable?: boolean;
  selectedBlockId?: string | null;
  onSelectBlock?: (blockId: string) => void;
}

const MIN_FONT_SIZE = 10;
const CHAR_WIDTH_RATIO = 0.6;
const LINE_HEIGHT_RATIO = 1.2;

const estimateFontSize = (text: string, width: number, height: number) => {
  if (!text || width <= 0 || height <= 0) {
    return MIN_FONT_SIZE;
  }
  const lines = text.split(/\n+/).filter((line) => line.trim().length > 0);
  const lineCount = Math.max(lines.length, 1);
  const longestLine = Math.max(
    ...lines.map((line) => line.length),
    text.length
  );
  const sizeByHeight = height / (lineCount * LINE_HEIGHT_RATIO);
  const sizeByWidth = width / (Math.max(longestLine, 1) * CHAR_WIDTH_RATIO);
  return Math.max(MIN_FONT_SIZE, Math.floor(Math.min(sizeByHeight, sizeByWidth)));
};

const MIN_BLOCK_SIZE = 30;

const PageViewer = ({ page, editable = false, selectedBlockId, onSelectBlock }: Props) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const [scale, setScale] = useState({ x: 1, y: 1 });
  const sessionId = useSessionStore((state) => state.sessionId);
  const updateBlockInStore = useSessionStore((state) => state.updateBlock);

  const recalcScale = () => {
    if (!imageRef.current || !containerRef.current) {
      return;
    }
    const { naturalWidth, naturalHeight } = imageRef.current;
    if (!naturalWidth || !naturalHeight) {
      return;
    }
    const renderedWidth = imageRef.current.clientWidth || containerRef.current.clientWidth;
    const renderedHeight = imageRef.current.clientHeight || containerRef.current.clientHeight;
    setScale({ x: renderedWidth / naturalWidth, y: renderedHeight / naturalHeight });
  };

  useEffect(() => {
    recalcScale();
    window.addEventListener("resize", recalcScale);
    return () => window.removeEventListener("resize", recalcScale);
  }, []);

  const commitGeometry = async (blockId: string, bbox: BoundingBox) => {
    if (!sessionId) {
      return;
    }
    try {
      const updated = await updateBlockGeometry({
        session_id: sessionId,
        page_index: page.page_index,
        block_id: blockId,
        bbox
      });
      updateBlockInStore(page.page_index, updated);
    } catch (err) {
      console.error("Failed to update geometry", err);
    }
  };

  const overlayClassName = ["viewer__overlay", editable ? "viewer__overlay--editable" : ""]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="viewer" ref={containerRef}>
      <img
        ref={imageRef}
        src={page.image_url}
        alt={`Page ${page.page_index + 1}`}
        onLoad={recalcScale}
      />
      <div className={overlayClassName}>
        {page.blocks.map((block) => {
          const text = block.translated_text?.trim();
          if (!text) {
            return null;
          }
          const [x, y, width, height] = block.bbox;
          const scaledWidth = Math.max(MIN_BLOCK_SIZE, width * scale.x);
          const scaledHeight = Math.max(MIN_BLOCK_SIZE, height * scale.y);
          const positionX = x * scale.x;
          const positionY = y * scale.y;
          const fontSize = estimateFontSize(text, scaledWidth, scaledHeight);

          const handleDragStop = (_: unknown, data: { x: number; y: number }) => {
            if (!editable) {
              return;
            }
            const bbox: BoundingBox = [
              Math.max(0, Math.round(data.x / scale.x)),
              Math.max(0, Math.round(data.y / scale.y)),
              Math.max(MIN_BLOCK_SIZE, Math.round(scaledWidth / scale.x)),
              Math.max(MIN_BLOCK_SIZE, Math.round(scaledHeight / scale.y))
            ];
            updateBlockInStore(page.page_index, { ...block, bbox });
            void commitGeometry(block.block_id, bbox);
          };

          const handleResizeStop = (
            _: unknown,
            __: unknown,
            ref: HTMLDivElement,
            ___: unknown,
            position: { x: number; y: number }
          ) => {
            if (!editable) {
              return;
            }
            const bbox: BoundingBox = [
              Math.max(0, Math.round(position.x / scale.x)),
              Math.max(0, Math.round(position.y / scale.y)),
              Math.max(MIN_BLOCK_SIZE, Math.round(ref.offsetWidth / scale.x)),
              Math.max(MIN_BLOCK_SIZE, Math.round(ref.offsetHeight / scale.y))
            ];
            updateBlockInStore(page.page_index, { ...block, bbox });
            void commitGeometry(block.block_id, bbox);
          };

          const bubbleClasses = ["viewer__bubble"];
          if (selectedBlockId === block.block_id) {
            bubbleClasses.push("viewer__bubble--selected");
          }

          return (
            <Rnd
              key={block.block_id}
              bounds="parent"
              size={{ width: scaledWidth, height: scaledHeight }}
              position={{ x: positionX, y: positionY }}
              disableDragging={!editable}
              enableResizing={
                editable
                  ? {
                      bottom: true,
                      bottomLeft: true,
                      bottomRight: true,
                      left: true,
                      right: true,
                      top: true,
                      topLeft: true,
                      topRight: true
                    }
                  : false
              }
              onDragStop={handleDragStop}
              onResizeStop={handleResizeStop}
              onMouseDown={(event) => {
                event.stopPropagation();
                onSelectBlock?.(block.block_id);
              }}
              className="viewer__bubble-wrapper"
            >
              <div className={bubbleClasses.join(" ")} style={{ fontSize }} title={block.original_text}>
                {text}
              </div>
            </Rnd>
          );
        })}
      </div>
    </div>
  );
};

export default PageViewer;
