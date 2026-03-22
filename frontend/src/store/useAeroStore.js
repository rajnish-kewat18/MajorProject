/**
 * store/useAeroStore.js
 * ---------------------
 * AeroVision M-04 — Global State Management (Zustand)
 * Manages all application state across components.
 */

import { create } from 'zustand'

const useAeroStore = create((set) => ({
  // ── Upload state ────────────────────────────────────────────────────────────
  uploadedFile:      null,
  uploadedImageUrl:  null,
  setUploadedFile: (file) => set({
    uploadedFile:     file,
    uploadedImageUrl: URL.createObjectURL(file),
  }),

  // ── Prediction state ────────────────────────────────────────────────────────
  predictions:       null,
  annotatedImageUrl: null,
  setPredictions: (predictions, annotatedImageUrl) =>
    set({ predictions, annotatedImageUrl }),

  // ── Suggestions state ───────────────────────────────────────────────────────
  suggestions: null,
  setSuggestions: (suggestions) => set({ suggestions }),

  // ── Loading states ──────────────────────────────────────────────────────────
  isAnalysing:    false,
  isFetchingSuggestions: false,
  setIsAnalysing:    (v) => set({ isAnalysing: v }),
  setIsFetchingSuggestions: (v) => set({ isFetchingSuggestions: v }),

  // ── Error state ─────────────────────────────────────────────────────────────
  error: null,
  setError: (error) => set({ error }),
  clearError: () => set({ error: null }),

  // ── Reset all ───────────────────────────────────────────────────────────────
  reset: () => set({
    uploadedFile:      null,
    uploadedImageUrl:  null,
    predictions:       null,
    annotatedImageUrl: null,
    suggestions:       null,
    isAnalysing:       false,
    isFetchingSuggestions: false,
    error:             null,
  }),
}))

export default useAeroStore
