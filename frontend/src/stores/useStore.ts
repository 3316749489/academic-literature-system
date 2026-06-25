import { create } from "zustand";

interface AppState {
  selectedLiteratureId: number | null;
  currentConversationId: number | null;
  selectLiterature: (id: number | null) => void;
  setConversation: (id: number | null) => void;
}

export const useStore = create<AppState>((set) => ({
  selectedLiteratureId: null,
  currentConversationId: null,
  selectLiterature: (id) => set({ selectedLiteratureId: id }),
  setConversation: (id) => set({ currentConversationId: id }),
}));
