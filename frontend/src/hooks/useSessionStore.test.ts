import { beforeEach, describe, expect, it } from "vitest";

import { useSessionStore } from "./useSessionStore";

const samplePage = {
  page_index: 0,
  image_url: "/storage/sample/page-1.png",
  blocks: [
    {
      block_id: "block-1",
      bbox: [0, 0, 100, 100] as [number, number, number, number],
      original_text: "こんにちは",
      translated_text: "Hello"
    }
  ]
};

beforeEach(() => {
  useSessionStore.getState().reset();
  window.localStorage.clear();
});

describe("useSessionStore", () => {
  it("sets session data", () => {
    useSessionStore.getState().setSession("abc", [samplePage]);
    const state = useSessionStore.getState();
    expect(state.sessionId).toBe("abc");
    expect(state.pages).toHaveLength(1);
    expect(state.currentPageIndex).toBe(0);
  });

  it("updates blocks", () => {
    useSessionStore.getState().setSession("abc", [samplePage]);
    useSessionStore.getState().updateBlock(0, {
      ...samplePage.blocks[0],
      translated_text: "Hi"
    });
    const updated = useSessionStore.getState().pages[0].blocks[0];
    expect(updated.translated_text).toBe("Hi");
  });

  it("adds and removes blocks", () => {
    useSessionStore.getState().setSession("abc", [samplePage]);
    const newBlock = {
      block_id: "block-2",
      bbox: [10, 10, 50, 50] as [number, number, number, number],
      original_text: "テスト",
      translated_text: "Test"
    };
    useSessionStore.getState().addBlock(0, newBlock);
    expect(useSessionStore.getState().pages[0].blocks).toHaveLength(2);
    useSessionStore.getState().removeBlock(0, "block-2");
    expect(useSessionStore.getState().pages[0].blocks).toHaveLength(1);
  });
});
