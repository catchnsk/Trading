import { create } from "zustand";
import type { User, Account, Position, Quote } from "@/types";

interface AppState {
  user: User | null;
  account: Account | null;
  positions: Position[];
  quotes: Record<string, Quote>;
  setUser: (user: User | null) => void;
  setAccount: (account: Account | null) => void;
  setPositions: (positions: Position[]) => void;
  updateQuotes: (quotes: Record<string, Quote>) => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  account: null,
  positions: [],
  quotes: {},
  setUser: (user) => set({ user }),
  setAccount: (account) => set({ account }),
  setPositions: (positions) => set({ positions }),
  updateQuotes: (quotes) =>
    set((state) => ({
      quotes: { ...state.quotes, ...quotes },
    })),
}));
