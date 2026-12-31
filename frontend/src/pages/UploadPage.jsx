import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Upload, FileText, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'
import BackendNotice from '../components/BackendNotice'
import api, { errorMessage } from '../utils/api'
import { useBackendStatus } from '../utils/backendStatus'

export default function UploadPage() {
  const { info } = useBackendStatus()
  const extensions = info?.upload.allowed_extensions ?? ['pdf', 'docx']
  const formats = extensions.map((ext) => ext.toUpperCase()).join(' ou ')
  const maxSizeMb = info?.upload.max_size_mb
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [dragActive, setDragActive] = useState(false)

  useEffect(() => {
    const element = document.querySelector('.upload-container')
    if (element) {
      setTimeout(() => element.classList.add('visible'), 100)
    }
  }, [])

  const selectFile = (selectedFile) => {
    if (!selectedFile) return
    setResult(null)

    const extension = selectedFile.name.split('.').pop().toLowerCase()
    if (!extensions.includes(extension)) {
      setError(`Format non pris en charge. Formats acceptés : ${formats}`)
    } else if (maxSizeMb && selectedFile.size > maxSizeMb * 1024 * 1024) {
      setError(`Fichier trop volumineux. Taille maximale : ${maxSizeMb} Mo`)
    } else {
      setError(null)
      setFile(selectedFile)
    }
  }

  const handleUpload = async () => {
    if (!file) return

    setUploading(true)
    setError(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await api.post('/documents/upload', formData, {
        timeout: 120000 // Large files on slow connections
      })
      
      setResult(response.data)
      setFile(null)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="upload-container scroll-animate" style={{ maxWidth: '900px', margin: '0 auto' }}>
      <BackendNotice />

      {/* Header */}
      <div style={{ textAlign: 'center', marginBottom: 'clamp(2rem, 5vw, 3rem)' }}>
        <h1 style={{ 
          fontSize: 'clamp(1.75rem, 5vw, 2.5rem)', 
          fontWeight: 900, 
          marginBottom: 'clamp(0.75rem, 2vw, 1rem)',
          background: 'linear-gradient(135deg, #00ff9d 0%, #00d4ff 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          letterSpacing: '-0.02em'
        }}>
          Téléverser un Contrat
        </h1>
        <p style={{ 
          fontSize: 'clamp(0.95rem, 3vw, 1.125rem)', 
          color: '#b0b0b0',
          padding: '0 1rem'
        }}>
          Importez votre contrat {formats} pour commencer l'analyse
        </p>
      </div>

      {/* Upload Box */}
      <div style={{
        background: 'rgba(0, 255, 157, 0.05)',
        border: '1px solid rgba(0, 255, 157, 0.2)',
        padding: 'clamp(2rem, 5vw, 3rem)',
        borderRadius: '1.5rem',
        boxShadow: '0 0 60px rgba(0, 255, 157, 0.1)',
        position: 'relative',
        overflow: 'hidden'
      }}>
        {/* Background glow */}
        <div style={{
          position: 'absolute',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          width: '400px',
          height: '400px',
          background: 'radial-gradient(circle, rgba(16, 185, 129, 0.15) 0%, transparent 70%)',
          filter: 'blur(60px)',
          pointerEvents: 'none'
        }}></div>

        <div style={{ position: 'relative', zIndex: 1 }}>
          {!file ? (
            <label className="file-picker" style={{ cursor: 'pointer', display: 'block', position: 'relative' }}>
              <div 
                style={{
                  border: dragActive ? '3px dashed #00ff9d' : '3px dashed rgba(16, 185, 129, 0.3)',
                  borderRadius: '1rem',
                  padding: 'clamp(2.5rem, 6vw, 4rem) clamp(1rem, 4vw, 2rem)',
                  textAlign: 'center',
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                  background: dragActive ? 'rgba(16, 185, 129, 0.1)' : 'transparent'
                }}
                onDragOver={(e) => {
                  e.preventDefault()
                  setDragActive(true)
                }}
                onDragLeave={(e) => {
                  e.preventDefault()
                  setDragActive(false)
                }}
                onDrop={(e) => {
                  e.preventDefault()
                  setDragActive(false)
                  selectFile(e.dataTransfer.files[0])
                }}
              >
                <div style={{
                  width: 'clamp(60px, 15vw, 80px)',
                  height: 'clamp(60px, 15vw, 80px)',
                  margin: '0 auto clamp(1rem, 3vw, 1.5rem)',
                  background: 'linear-gradient(135deg, #00ff9d 0%, #00d4aa 100%)',
                  borderRadius: '1.25rem',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 0 40px rgba(16, 185, 129, 0.4)',
                  animation: dragActive ? 'float 2s ease-in-out infinite' : 'none'
                }}>
                  <Upload size={window.innerWidth < 640 ? 32 : 40} style={{ color: '#000' }} />
                </div>
                
                <p style={{ 
                  fontSize: 'clamp(1.125rem, 3vw, 1.375rem)', 
                  marginBottom: '0.75rem',
                  fontWeight: 700,
                  color: '#ffffff'
                }}>
                  Glissez votre fichier ici
                </p>
                <p style={{ 
                  color: '#b0b0b0', 
                  fontSize: 'clamp(0.875rem, 2.5vw, 1rem)',
                  marginBottom: 'clamp(1rem, 3vw, 1.5rem)'
                }}>
                  ou cliquez pour parcourir
                </p>
                <div style={{
                  display: 'inline-block',
                  background: 'linear-gradient(135deg, #00ff9d 0%, #00d4aa 100%)',
                  color: '#000',
                  padding: 'clamp(0.75rem, 2vw, 0.875rem) clamp(1.5rem, 4vw, 2rem)',
                  borderRadius: '0.75rem',
                  fontWeight: 700,
                  fontSize: 'clamp(0.875rem, 2.5vw, 1rem)',
                  boxShadow: '0 0 30px rgba(16, 185, 129, 0.4)',
                  transition: 'all 0.3s'
                }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.transform = 'scale(1.05)'
                    e.currentTarget.style.boxShadow = '0 0 40px rgba(16, 185, 129, 0.6)'
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.transform = 'scale(1)'
                    e.currentTarget.style.boxShadow = '0 0 30px rgba(16, 185, 129, 0.4)'
                  }}
                >
                  Sélectionner un fichier
                </div>
                <p style={{ 
                  color: '#909090', 
                  fontSize: 'clamp(0.8rem, 2vw, 0.875rem)',
                  marginTop: 'clamp(1rem, 3vw, 1.5rem)',
                  fontWeight: 500
                }}>
                  {formats}{maxSizeMb && ` • Maximum ${maxSizeMb} Mo`}
                </p>
              </div>
              <input
                type="file"
                accept={extensions.map((ext) => `.${ext}`).join(',')}
                onChange={(e) => selectFile(e.target.files[0])}
                className="visually-hidden"
              />
            </label>
          ) : (
            <div style={{ textAlign: 'center' }}>
              {/* File Preview */}
              <div style={{
                background: 'rgba(16, 185, 129, 0.1)',
                padding: 'clamp(1.5rem, 4vw, 2rem)',
                borderRadius: '1rem',
                marginBottom: 'clamp(1.5rem, 4vw, 2rem)',
                border: '2px solid rgba(16, 185, 129, 0.3)'
              }}>
                <div style={{
                  width: 'clamp(56px, 15vw, 72px)',
                  height: 'clamp(56px, 15vw, 72px)',
                  margin: '0 auto 1rem',
                  background: 'linear-gradient(135deg, #00ff9d 0%, #00d4aa 100%)',
                  borderRadius: '1rem',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 0 40px rgba(16, 185, 129, 0.4)'
                }}>
                  <FileText size={window.innerWidth < 640 ? 28 : 36} style={{ color: '#000' }} />
                </div>
                <p style={{ 
                  fontSize: 'clamp(1rem, 3vw, 1.25rem)', 
                  marginBottom: '0.5rem',
                  fontWeight: 700,
                  color: '#ffffff',
                  wordBreak: 'break-word',
                  padding: '0 0.5rem'
                }}>
                  {file.name}
                </p>
                <p style={{ 
                  color: '#b0b0b0', 
                  fontSize: 'clamp(0.85rem, 2.5vw, 0.95rem)',
                  fontWeight: 500
                }}>
                  {(file.size / 1024 / 1024).toFixed(2)} Mo
                </p>
              </div>
              
              {/* Actions */}
              <div style={{ display: 'flex', gap: 'clamp(0.75rem, 2vw, 1rem)', justifyContent: 'center', flexWrap: 'wrap' }}>
                <button
                  onClick={handleUpload}
                  disabled={uploading}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.75rem',
                    background: uploading ? '#909090' : 'linear-gradient(135deg, #00ff9d 0%, #00d4aa 100%)',
                    color: uploading ? '#d1d5db' : '#000',
                    padding: 'clamp(0.875rem, 3vw, 1rem) clamp(1.75rem, 5vw, 2.5rem)',
                    borderRadius: '0.875rem',
                    border: 'none',
                    cursor: uploading ? 'not-allowed' : 'pointer',
                    fontSize: 'clamp(0.95rem, 2.5vw, 1.0625rem)',
                    fontWeight: 800,
                    boxShadow: uploading ? 'none' : '0 0 40px rgba(16, 185, 129, 0.5)',
                    transition: 'all 0.3s'
                  }}
                  onMouseEnter={(e) => {
                    if (!uploading) {
                      e.currentTarget.style.transform = 'translateY(-2px)'
                      e.currentTarget.style.boxShadow = '0 0 60px rgba(16, 185, 129, 0.7)'
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!uploading) {
                      e.currentTarget.style.transform = 'translateY(0)'
                      e.currentTarget.style.boxShadow = '0 0 40px rgba(16, 185, 129, 0.5)'
                    }
                  }}
                >
                  {uploading ? (
                    <>
                      <Loader2 size={window.innerWidth < 640 ? 18 : 20} style={{ animation: 'spin 1s linear infinite' }} />
                      Téléversement...
                    </>
                  ) : (
                    <>
                      <Upload size={window.innerWidth < 640 ? 18 : 20} />
                      Téléverser
                    </>
                  )}
                </button>
                
                <button
                  onClick={() => setFile(null)}
                  disabled={uploading}
                  style={{
                    background: 'rgba(16, 185, 129, 0.1)',
                    color: '#00ff9d',
                    padding: 'clamp(0.875rem, 3vw, 1rem) clamp(1.5rem, 4vw, 2rem)',
                    borderRadius: '0.875rem',
                    border: '1px solid rgba(16, 185, 129, 0.3)',
                    cursor: uploading ? 'not-allowed' : 'pointer',
                    fontSize: 'clamp(0.95rem, 2.5vw, 1.0625rem)',
                    fontWeight: 700,
                    transition: 'all 0.3s'
                  }}
                  onMouseEnter={(e) => {
                    if (!uploading) {
                      e.currentTarget.style.borderColor = 'rgba(16, 185, 129, 0.5)'
                      e.currentTarget.style.background = 'rgba(16, 185, 129, 0.15)'
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!uploading) {
                      e.currentTarget.style.borderColor = 'rgba(16, 185, 129, 0.3)'
                      e.currentTarget.style.background = 'rgba(16, 185, 129, 0.1)'
                    }
                  }}
                >
                  Annuler
                </button>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div style={{
              marginTop: '2rem',
              padding: '1.25rem 1.5rem',
              background: 'rgba(239, 68, 68, 0.1)',
              borderRadius: '0.875rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.75rem',
              color: '#ef4444',
              border: '1px solid rgba(239, 68, 68, 0.3)',
              animation: 'fadeIn 0.3s ease-out'
            }}>
              <AlertCircle size={22} style={{ flexShrink: 0 }} />
              <span style={{ fontWeight: 600, fontSize: '0.95rem' }}>{error}</span>
            </div>
          )}

          {/* Success Message */}
          {result && (
            <div style={{
              marginTop: '2rem',
              padding: '1.25rem 1.5rem',
              background: 'rgba(16, 185, 129, 0.1)',
              borderRadius: '0.875rem',
              border: '1px solid rgba(16, 185, 129, 0.3)',
              animation: 'fadeIn 0.3s ease-out'
            }}>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                color: '#00ff9d',
                marginBottom: '0.75rem'
              }}>
                <CheckCircle size={22} />
                <span style={{ fontWeight: 700, fontSize: '1.0625rem' }}>
                  Document téléversé avec succès!
                </span>
              </div>
              <p style={{ color: '#b0b0b0', fontSize: '0.95rem', marginLeft: '2rem' }}>
                {result.filename} est prêt à être indexé.{' '}
                <Link to="/documents" style={{ color: '#00d4ff', fontWeight: 700 }}>Voir mes documents</Link>
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
