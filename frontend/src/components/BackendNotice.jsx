import { Github, Info, Key } from 'lucide-react'
import { useBackendStatus } from '../utils/backendStatus'
import { API_URL, GITHUB_URL } from '../utils/config'

// Explains why the app is not fully usable. Shows nothing when everything works.
export default function BackendNotice() {
  const { state, info } = useBackendStatus()

  if (state === 'demo') {
    return (
      <Notice icon={<Info size={24} />} color="251, 191, 36" title="Mode Démo">
        <p>
          Cet environnement est une démonstration, sans backend. Pour une utilisation complète,
          clonez le projet et exécutez-le localement.
        </p>
        {GITHUB_URL && (
          <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer" style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.5rem',
            marginTop: '0.75rem',
            background: 'linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%)',
            color: '#000',
            padding: '0.5rem 1rem',
            borderRadius: '0.5rem',
            fontWeight: 700,
            textDecoration: 'none'
          }}>
            <Github size={18} />
            Voir sur GitHub
          </a>
        )}
      </Notice>
    )
  }

  if (state === 'offline') {
    return (
      <Notice icon={<Info size={24} />} color="239, 68, 68" title="Backend hors ligne">
        <p>Le backend ({API_URL}) ne répond pas. Vérifiez qu'il est démarré et qu'il autorise ce site.</p>
      </Notice>
    )
  }

  if (state === 'online' && !info.llm.configured) {
    return (
      <Notice icon={<Key size={24} />} color="0, 212, 255" title="Configuration requise">
        <p>
          Vous pouvez téléverser et indexer des documents, mais le chat et l'analyse ont besoin d'un LLM.
          {' '}{info.llm.error}
        </p>
      </Notice>
    )
  }

  return null
}

function Notice({ icon, color, title, children }) {
  return (
    <div role="status" style={{
      background: `rgba(${color}, 0.1)`,
      border: `1px solid rgba(${color}, 0.3)`,
      borderRadius: '1rem',
      padding: 'clamp(1rem, 3vw, 1.25rem) clamp(1rem, 4vw, 1.5rem)',
      marginBottom: 'clamp(1.5rem, 4vw, 2rem)',
      display: 'flex',
      alignItems: 'flex-start',
      gap: 'clamp(0.75rem, 2vw, 1rem)',
      color: '#b0b0b0',
      fontSize: 'clamp(0.85rem, 2vw, 0.95rem)',
      lineHeight: 1.6
    }}>
      <div style={{ color: `rgb(${color})`, flexShrink: 0 }}>{icon}</div>
      <div style={{ flex: 1, minWidth: 0, overflowWrap: 'anywhere' }}>
        <h3 style={{ color: `rgb(${color})`, fontSize: 'clamp(0.95rem, 2.5vw, 1.0625rem)', marginBottom: '0.5rem' }}>
          {title}
        </h3>
        {children}
      </div>
    </div>
  )
}
