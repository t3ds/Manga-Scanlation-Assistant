import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { PagePayload, TextBlock } from "../lib/types";

interface SessionState {
  sessionId: string | null;
  pages: PagePayload[];
  currentPageIndex: number;
  setSession: (sessionId: string, pages: PagePayload[]) => void;
  setCurrentPage: (index: number) => void;
  setPages: (pages: PagePayload[]) => void;
  updateBlock: (pageIndex: number, block: TextBlock) => void;
  addBlock: (pageIndex: number, block: TextBlock) => void;
  removeBlock: (pageIndex: number, blockId: string) => void;
  reset: () => void;
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      sessionId: null,
      pages: [],
      currentPageIndex: 0,
      setSession: (sessionId, pages) =>
        set({ sessionId, pages, currentPageIndex: 0 }),
      setCurrentPage: (index) => set({ currentPageIndex: index }),
      setPages: (pages) => set((state) => ({ ...state, pages })),
      updateBlock: (pageIndex, updatedBlock) =>
        set((state) => ({
          pages: state.pages.map((page) =>
            page.page_index === pageIndex
              ? {
                  ...page,
                  blocks: page.blocks.map((block) =>
                    block.block_id === updatedBlock.block_id
                      ? updatedBlock
                      : block
                  )
                }
              : page
          )
        })),
      addBlock: (pageIndex, newBlock) =>
        set((state) => ({
          pages: state.pages.map((page) =>
            page.page_index === pageIndex
              ? { ...page, blocks: [...page.blocks, newBlock] }
              : page
          )
        })),
      removeBlock: (pageIndex, blockId) =>
        set((state) => ({
          pages: state.pages.map((page) =>
            page.page_index === pageIndex
              ? {
                  ...page,
                  blocks: page.blocks.filter((block) => block.block_id !== blockId)
                }
              : page
          )
        })),
      reset: () => set({ sessionId: null, pages: [], currentPageIndex: 0 })
    }),
    { name: "manga-editor-session" }
  )
);
