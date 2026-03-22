/**
 * services/api.js
 * ---------------
 * AeroVision M-04 — API Service Layer
 * All HTTP calls to the FastAPI backend (M-03) are centralised here.
 * Base URL: http://localhost:8000
 */

import axios from 'axios'

const BASE_URL = 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 120000, // 2 min timeout — model inference can be slow on CPU
})

/**
 * POST /api/predict
 * Upload an aerial image and get land-feature predictions + annotated image URL.
 *
 * @param {File} imageFile - The aerial image file to upload
 * @returns {Promise<{predictions: Object, annotated_image_url: string}>}
 */
export const predictImage = async (imageFile) => {
  const formData = new FormData()
  formData.append('file', imageFile)

  const response = await api.post('/api/predict', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return response.data
}

/**
 * POST /api/suggestions
 * Send prediction percentages to GPT-4 and get planning suggestions.
 *
 * @param {Object} predictions - {class_name: percentage} dict
 * @returns {Promise<{pros: string[], cons: string[], recommendations: Object[]}>}
 */
export const getSuggestions = async (predictions) => {
  const response = await api.post('/api/suggestions', { predictions })
  return response.data
}

/**
 * GET /api/annotated-image
 * Returns the full URL to the annotated image served by the backend.
 *
 * @returns {string} Full URL to the annotated image
 */
export const getAnnotatedImageUrl = () => {
  return `${BASE_URL}/api/annotated-image`
}

/**
 * GET /api/download/pdf
 * Trigger PDF report download.
 */
export const downloadPDF = () => {
  window.open(`${BASE_URL}/api/download/pdf`, '_blank')
}

/**
 * GET /api/download/docx
 * Trigger DOCX report download.
 */
export const downloadDOCX = () => {
  window.open(`${BASE_URL}/api/download/docx`, '_blank')
}

/**
 * GET /api/health
 * Check if backend is running.
 *
 * @returns {Promise<{status: string}>}
 */
export const checkHealth = async () => {
  const response = await api.get('/api/health')
  return response.data
}
