import BackendNotice from '../components/BackendNotice'
import api, { errorMessage } from '../utils/api'
import { useBackendStatus } from '../utils/backendStatus'
import { FileSearch, FileText, MessageSquare, RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

export default function DocumentsPage() {
  const { state } = useBackendStatus()
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchDocuments = useCallback(async () => {
    try {
      const response = await api.get('/documents')
      setDocuments(response.data)
      setError(null)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  // Load the documents, and again when the backend comes back
  useEffect(() => {
    fetchDocuments()
  }, [fetchDocuments, state])

  // Follow the documents being indexed, including those started before opening the page
  const isIndexing = documents.some((doc) => doc.status === 'processing')
  useEffect(() => {
    if (!isIndexing) return
    const timer = setInterval(fetchDocuments, 2000)
    return () => clearInterval(timer)
  }, [isIndexing, fetchDocuments])

  if (loading) {
    return (
      <div style={{ 
        textAlign: 'center', 
        padding: '4rem 2rem',
        color: '#b0b0b0'
      }}>
        <RefreshCw size={48} style={{ 
          color: '#00ff9d', 
          animation: 'spin 1s linear infinite',
          margin: '0 auto 1rem'
        }} />
        <p>Chargement des documents...</p>
      </div>
    )
  }

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      <div style={{ marginBottom: 'clamp(1.5rem, 4vw, 2rem)' }}>
        <h1 style={{ 
          fontSize: 'clamp(1.75rem, 5vw, 2.5rem)', 
          fontWeight: 900, 
          marginBottom: '0.75rem',
          background: 'linear-gradient(135deg, #00ff9d 0%, #00d4ff 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          letterSpacing: '-0.02em'
        }}>
          Mes Documents
        </h1>
        <p style={{ color: '#b0b0b0', fontSize: 'clamp(0.95rem, 2.5vw, 1.0625rem)' }}>
          {error ? 'Documents indisponibles' : `${documents.length} document(s) téléchargé(s)`}
        </p>
      </div>

      <BackendNotice />

      {state === 'demo' ? null : error ? (
        <div style={{ textAlign: 'center', color: '#ef4444', padding: '2rem' }}>
          <p style={{ marginBottom: '1rem', fontWeight: 600 }}>{error}</p>
          <button onClick={fetchDocuments} style={{
            background: 'rgba(0, 255, 157, 0.1)',
            color: '#00ff9d',
            border: '1px solid rgba(0, 255, 157, 0.3)',
            padding: '0.625rem 1.25rem',
            borderRadius: '0.625rem',
            fontWeight: 700,
            cursor: 'pointer'
          }}>
            Réessayer
          </button>
        </div>
      ) : documents.length === 0 ? (
        <div style={{
          background: 'rgba(0, 255, 157, 0.05)',
          border: '1px solid rgba(0, 255, 157, 0.2)',
          padding: '4rem 3rem',
          borderRadius: '1.5rem',
          textAlign: 'center',
          boxShadow: '0 0 60px rgba(0, 255, 157, 0.1)'
        }}>
          <FileText size={64} style={{ color: '#00ff9d', margin: '0 auto 1.5rem', opacity: 0.5 }} />
          <p style={{ color: '#ffffff', marginBottom: '0.5rem', fontSize: '1.25rem', fontWeight: 600 }}>
            Aucun document téléchargé
          </p>
          <p style={{ color: '#b0b0b0', marginBottom: '2rem' }}>
            Commencez par télécharger un contrat pour l'analyser
          </p>
          <Link
            to="/upload"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.5rem',
              background: 'linear-gradient(135deg, #00ff9d 0%, #00d4ff 100%)',
              color: '#050811',
              padding: '0.875rem 2rem',
              borderRadius: '0.75rem',
              textDecoration: 'none',
              fontWeight: 700,
              boxShadow: '0 0 30px rgba(0, 255, 157, 0.4)',
              transition: 'all 0.3s'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-2px)'
              e.currentTarget.style.boxShadow = '0 0 40px rgba(0, 255, 157, 0.6)'
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)'
              e.currentTarget.style.boxShadow = '0 0 30px rgba(0, 255, 157, 0.4)'
            }}
          >
            <FileText size={20} />
            Télécharger un document
          </Link>
        </div>
      ) : (
        <div style={{ display: 'grid', gap: '1.25rem' }}>
          {documents.map((doc) => (
            <DocumentCard key={doc.id} document={doc} onIndexing={fetchDocuments} />
          ))}
        </div>
      )}
    </div>
  )
}

const STATUS_LABELS = {
  uploaded: 'À indexer',
  processing: 'Indexation',
  indexed: 'Indexé',
  failed: 'Échec'
}

function DocumentCard({ document, onIndexing }) {
  const [indexing, setIndexing] = useState(false)
  const [error, setError] = useState(null)

  const statusColors = {
    uploaded: '#f59e0b',
    processing: '#00d4ff',
    indexed: '#00ff9d',
    failed: '#ef4444',
  }

  const handleIndex = async () => {
    setIndexing(true)
    setError(null)
    try {
      await api.post(`/documents/${document.id}/index`)
      await onIndexing()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setIndexing(false)
    }
  }

  const isIndexed = document.status === 'indexed'
  const isFailed = document.status === 'failed'
  const isProcessing = document.status === 'processing' || indexing

  return (
    <div style={{
      background: 'rgba(0, 255, 157, 0.05)',
      border: '1px solid rgba(0, 255, 157, 0.2)',
      padding: 'clamp(1rem, 3vw, 1.5rem)',
      borderRadius: '1.25rem',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      flexWrap: 'wrap',
      gap: 'clamp(1rem, 3vw, 1.25rem)',
      boxShadow: '0 0 30px rgba(0, 255, 157, 0.1)',
      transition: 'all 0.3s',
      position: 'relative',
      overflow: 'hidden'
    }}
    onMouseEnter={(e) => {
      e.currentTarget.style.borderColor = 'rgba(0, 255, 157, 0.4)'
      e.currentTarget.style.boxShadow = '0 0 50px rgba(0, 255, 157, 0.2)'
    }}
    onMouseLeave={(e) => {
      e.currentTarget.style.borderColor = 'rgba(0, 255, 157, 0.2)'
      e.currentTarget.style.boxShadow = '0 0 30px rgba(0, 255, 157, 0.1)'
    }}>
      {/* Glow effect */}
      <div style={{
        position: 'absolute',
        top: '50%',
        left: '-50px',
        transform: 'translateY(-50%)',
        width: '100px',
        height: '100px',
        background: 'radial-gradient(circle, rgba(0, 255, 157, 0.15) 0%, transparent 70%)',
        filter: 'blur(30px)',
        pointerEvents: 'none'
      }}></div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 'clamp(0.875rem, 3vw, 1.25rem)', flex: 1, minWidth: '200px', position: 'relative' }}>
        <div style={{
          background: 'linear-gradient(135deg, #00ff9d 0%, #00d4ff 100%)',
          padding: 'clamp(0.625rem, 2vw, 0.875rem)',
          borderRadius: '0.875rem',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 0 20px rgba(0, 255, 157, 0.3)',
          flexShrink: 0
        }}>
          <FileText size={window.innerWidth < 640 ? 20 : 28} style={{ color: '#050811' }} />
        </div>
        <div>
          <h3 style={{ 
            fontWeight: 700, 
            marginBottom: '0.5rem', 
            color: '#ffffff',
            fontSize: 'clamp(0.95rem, 2.5vw, 1.0625rem)',
            wordBreak: 'break-word'
          }}>
            {document.filename}
          </h3>
          <div style={{ 
            fontSize: 'clamp(0.75rem, 2vw, 0.875rem)', 
            color: '#b0b0b0',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            flexWrap: 'wrap'
          }}>
            <span style={{ 
              textTransform: 'capitalize',
              color: '#909090'
            }}>
              {document.doc_type === 'contract' ? 'Contrat' : document.doc_type}
            </span>
            <span>•</span>
            <span style={{ 
              color: statusColors[document.status] || '#b0b0b0', 
              fontWeight: 700,
              textTransform: 'capitalize'
            }}>
              {STATUS_LABELS[document.status] || document.status}
            </span>
            {document.num_pages && (
              <>
                <span>•</span>
                <span>{document.num_pages} pages</span>
              </>
            )}
            <span>•</span>
            <span>{new Date(document.upload_date).toLocaleDateString('fr-FR')}</span>
          </div>
          {(error || document.error_message) && (
            <p style={{ fontSize: '0.8125rem', color: '#ef4444', marginTop: '0.5rem', fontWeight: 600 }}>
              {error || document.error_message}
            </p>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', gap: 'clamp(0.5rem, 2vw, 0.75rem)', flexWrap: 'wrap', position: 'relative', justifyContent: window.innerWidth < 640 ? 'flex-start' : 'flex-end', width: window.innerWidth < 640 ? '100%' : 'auto' }}>
        {!isIndexed && !isProcessing && (
          <button
            onClick={handleIndex}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
              padding: 'clamp(0.5rem, 1.5vw, 0.625rem) clamp(0.875rem, 3vw, 1.25rem)',
              background: isFailed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)',
              color: isFailed ? '#ef4444' : '#f59e0b',
              border: `1px solid ${isFailed ? 'rgba(239, 68, 68, 0.3)' : 'rgba(245, 158, 11, 0.3)'}`,
              borderRadius: '0.625rem',
              fontSize: 'clamp(0.8rem, 2vw, 0.875rem)',
              fontWeight: 700,
              cursor: 'pointer',
              transition: 'all 0.3s'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = isFailed ? 'rgba(239, 68, 68, 0.25)' : 'rgba(245, 158, 11, 0.25)'
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = isFailed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)'
            }}
          >
            <RefreshCw size={window.innerWidth < 640 ? 14 : 16} />
            {isFailed ? 'Réessayer' : 'Indexer'}
          </button>
        )}

        {isProcessing && (
          <span style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: 'clamp(0.5rem, 1.5vw, 0.625rem) clamp(0.875rem, 3vw, 1.25rem)',
            background: 'rgba(0, 212, 255, 0.15)',
            color: '#00d4ff',
            border: '1px solid rgba(0, 212, 255, 0.3)',
            borderRadius: '0.625rem',
            fontSize: 'clamp(0.8rem, 2vw, 0.875rem)',
            fontWeight: 700
          }}>
            <RefreshCw size={window.innerWidth < 640 ? 14 : 16} style={{ animation: 'spin 1s linear infinite' }} />
            Indexation...
          </span>
        )}

        <Link
          to={`/chat/${document.id}`}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: 'clamp(0.5rem, 1.5vw, 0.625rem) clamp(0.875rem, 3vw, 1.25rem)',
            background: isIndexed ? 'rgba(0, 212, 255, 0.15)' : 'rgba(128, 128, 128, 0.15)',
            color: isIndexed ? '#00d4ff' : '#808080',
            border: `1px solid ${isIndexed ? 'rgba(0, 212, 255, 0.3)' : 'rgba(128, 128, 128, 0.3)'}`,
            borderRadius: '0.625rem',
            textDecoration: 'none',
            fontSize: 'clamp(0.8rem, 2vw, 0.875rem)',
            fontWeight: 700,
            pointerEvents: isIndexed ? 'auto' : 'none',
            transition: 'all 0.3s'
          }}
          onMouseEnter={(e) => {
            if (isIndexed) {
              e.currentTarget.style.background = 'rgba(0, 212, 255, 0.25)'
            }
          }}
          onMouseLeave={(e) => {
            if (isIndexed) {
              e.currentTarget.style.background = 'rgba(0, 212, 255, 0.15)'
            }
          }}
        >
          <MessageSquare size={window.innerWidth < 640 ? 14 : 16} />
          Chat
        </Link>

        <Link
          to={`/analysis/${document.id}`}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: 'clamp(0.5rem, 1.5vw, 0.625rem) clamp(0.875rem, 3vw, 1.25rem)',
            background: isIndexed ? 'rgba(0, 255, 157, 0.15)' : 'rgba(128, 128, 128, 0.15)',
            color: isIndexed ? '#00ff9d' : '#808080',
            border: `1px solid ${isIndexed ? 'rgba(0, 255, 157, 0.3)' : 'rgba(128, 128, 128, 0.3)'}`,
            borderRadius: '0.625rem',
            textDecoration: 'none',
            fontSize: 'clamp(0.8rem, 2vw, 0.875rem)',
            fontWeight: 700,
            pointerEvents: isIndexed ? 'auto' : 'none',
            transition: 'all 0.3s'
          }}
          onMouseEnter={(e) => {
            if (isIndexed) {
              e.currentTarget.style.background = 'rgba(0, 255, 157, 0.25)'
            }
          }}
          onMouseLeave={(e) => {
            if (isIndexed) {
              e.currentTarget.style.background = 'rgba(0, 255, 157, 0.15)'
            }
          }}
        >
          <FileSearch size={window.innerWidth < 640 ? 14 : 16} />
          Analyser
        </Link>
      </div>
    </div>
  )
}
