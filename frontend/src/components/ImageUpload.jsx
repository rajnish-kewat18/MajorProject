/**
 * components/ImageUpload.jsx
 * --------------------------
 * AeroVision M-04 — Section 1: Image Upload
 * Drag-and-drop or click-to-upload aerial image.
 * Triggers /api/predict on Analyse button click.
 */

import { useState, useRef, useCallback } from 'react'
import useAeroStore from '../store/useAeroStore'
import { predictImage, getSuggestions, getAnnotatedImageUrl } from '../services/api'

const ACCEPTED_TYPES = ['image/png', 'image/jpeg', 'image/jpg', 'image/tiff']

export default function ImageUpload() {
  const [isDragging, setIsDragging] = useState(false)
  const fileInputRef = useRef(null)

  const {
    uploadedFile, uploadedImageUrl, setUploadedFile,
    setPredictions, setSuggestions,
    isAnalysing, setIsAnalysing,
    setIsFetchingSuggestions,
    setError, clearError, reset,
  } = useAeroStore()

  const handleFile = useCallback((file) => {
    if (!file) return
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setError('Invalid file type. Please upload PNG, JPG, or TIFF.')
      return
    }
    if (file.size > 20 * 1024 * 1024) {
      setError('File too large. Maximum size is 20MB.')
      return
    }
    clearError()
    reset()
    setUploadedFile(file)
  }, [setUploadedFile, setError, clearError, reset])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    handleFile(file)
  }, [handleFile])

  const handleDragOver = (e) => { e.preventDefault(); setIsDragging(true) }
  const handleDragLeave = () => setIsDragging(false)

  const handleAnalyse = async () => {
    if (!uploadedFile) return
    clearError()
    setIsAnalysing(true)

    try {
      // Step 1 — Run prediction + annotation
      const result = await predictImage(uploadedFile)
      const annotatedUrl = getAnnotatedImageUrl() + '?t=' + Date.now()
      setPredictions(result.predictions, annotatedUrl)

      // Step 2 — Get GPT-4 suggestions
      setIsFetchingSuggestions(true)
      const suggestions = await getSuggestions(result.predictions)
      setSuggestions(suggestions)

    } catch (err) {
      const msg = err.response?.data?.detail?.detail
              || err.response?.data?.detail
              || err.message
              || 'Analysis failed. Make sure the backend API is running.'
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally {
      setIsAnalysing(false)
      setIsFetchingSuggestions(false)
    }
  }

  return (
    <section style={styles.section}>
      {/* Section header */}
      <div style={styles.sectionHeader}>
        <span style={styles.sectionNumber}>01</span>
        <div>
          <h2 style={styles.sectionTitle}>Upload Aerial Image</h2>
          <p style={styles.sectionSub}>Supports PNG, JPG, TIFF — max 20MB</p>
        </div>
      </div>

      {/* Drop zone */}
      <div
        style={{
          ...styles.dropZone,
          ...(isDragging ? styles.dropZoneActive : {}),
          ...(uploadedFile ? styles.dropZoneUploaded : {}),
        }}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !uploadedFile && fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".png,.jpg,.jpeg,.tiff,.tif"
          style={{ display: 'none' }}
          onChange={(e) => handleFile(e.target.files[0])}
        />

        {uploadedFile ? (
          <div style={styles.previewContainer}>
            <img
              src={uploadedImageUrl}
              alt="Uploaded aerial"
              style={styles.previewImage}
            />
            <div style={styles.previewOverlay}>
              <span style={styles.fileName}>{uploadedFile.name}</span>
              <span style={styles.fileSize}>
                {(uploadedFile.size / (1024*1024)).toFixed(2)} MB
              </span>
              <button
                style={styles.changeBtn}
                onClick={(e) => { e.stopPropagation(); reset(); fileInputRef.current?.click() }}
              >
                Change Image
              </button>
            </div>
          </div>
        ) : (
          <div style={styles.dropContent}>
            <div style={styles.uploadIcon}>
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
            </div>
            <p style={styles.dropText}>Drag &amp; drop aerial image here</p>
            <p style={styles.dropSubText}>or click to browse files</p>
          </div>
        )}
      </div>

      {/* Analyse button */}
      {uploadedFile && (
        <button
          style={{
            ...styles.analyseBtn,
            ...(isAnalysing ? styles.analyseBtnLoading : {}),
          }}
          onClick={handleAnalyse}
          disabled={isAnalysing}
        >
          {isAnalysing ? (
            <>
              <span style={styles.spinner} />
              Analysing... this may take a minute
            </>
          ) : (
            <>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8"/>
                <line x1="21" y1="21" x2="16.65" y2="16.65"/>
              </svg>
              Analyse Image
            </>
          )}
        </button>
      )}
    </section>
  )
}

const styles = {
  section: {
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-lg)',
    padding: '2rem',
    boxShadow: 'var(--shadow-card)',
    animation: 'fadeInUp 0.5s ease forwards',
  },
  sectionHeader: {
    display: 'flex',
    alignItems: 'center',
    gap: '1rem',
    marginBottom: '1.5rem',
  },
  sectionNumber: {
    fontFamily: 'Syne, sans-serif',
    fontSize: '2.5rem',
    fontWeight: 800,
    color: 'var(--accent-blue)',
    opacity: 0.4,
    lineHeight: 1,
  },
  sectionTitle: {
    fontSize: '1.25rem',
    fontWeight: 700,
    color: 'var(--text-primary)',
  },
  sectionSub: {
    fontSize: '0.85rem',
    color: 'var(--text-muted)',
    marginTop: '2px',
  },
  dropZone: {
    border: '2px dashed var(--border-light)',
    borderRadius: 'var(--radius-md)',
    minHeight: '220px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    cursor: 'pointer',
    transition: 'all 0.25s ease',
    background: 'rgba(41,128,185,0.03)',
    overflow: 'hidden',
    position: 'relative',
  },
  dropZoneActive: {
    border: '2px dashed var(--accent-cyan)',
    background: 'rgba(0,212,255,0.06)',
    boxShadow: '0 0 30px rgba(0,212,255,0.1)',
  },
  dropZoneUploaded: {
    border: '2px solid var(--border)',
    cursor: 'default',
  },
  dropContent: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '0.75rem',
    padding: '2rem',
  },
  uploadIcon: {
    color: 'var(--accent-blue)',
    opacity: 0.7,
  },
  dropText: {
    fontSize: '1rem',
    color: 'var(--text-secondary)',
    fontWeight: 500,
  },
  dropSubText: {
    fontSize: '0.85rem',
    color: 'var(--text-muted)',
  },
  previewContainer: {
    width: '100%',
    position: 'relative',
  },
  previewImage: {
    width: '100%',
    maxHeight: '300px',
    objectFit: 'cover',
    display: 'block',
    borderRadius: 'var(--radius-md)',
  },
  previewOverlay: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    background: 'linear-gradient(transparent, rgba(8,12,20,0.95))',
    padding: '1.5rem 1rem 1rem',
    display: 'flex',
    alignItems: 'center',
    gap: '1rem',
    flexWrap: 'wrap',
  },
  fileName: {
    fontSize: '0.85rem',
    color: 'var(--text-primary)',
    fontWeight: 500,
    flex: 1,
  },
  fileSize: {
    fontSize: '0.8rem',
    color: 'var(--text-muted)',
  },
  changeBtn: {
    background: 'rgba(41,128,185,0.2)',
    border: '1px solid var(--accent-blue)',
    color: 'var(--accent-blue)',
    padding: '0.3rem 0.8rem',
    borderRadius: 'var(--radius-sm)',
    fontSize: '0.8rem',
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
  analyseBtn: {
    marginTop: '1.25rem',
    width: '100%',
    padding: '0.9rem',
    background: 'linear-gradient(135deg, var(--accent-blue), #1a5276)',
    border: 'none',
    borderRadius: 'var(--radius-md)',
    color: 'white',
    fontSize: '1rem',
    fontWeight: 600,
    fontFamily: 'Syne, sans-serif',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '0.6rem',
    cursor: 'pointer',
    transition: 'all 0.25s ease',
    boxShadow: '0 4px 20px rgba(41,128,185,0.4)',
    letterSpacing: '0.02em',
  },
  analyseBtnLoading: {
    opacity: 0.7,
    cursor: 'not-allowed',
  },
  spinner: {
    display: 'inline-block',
    width: '16px',
    height: '16px',
    border: '2px solid rgba(255,255,255,0.3)',
    borderTopColor: 'white',
    borderRadius: '50%',
    animation: 'spin 0.8s linear infinite',
  },
}
