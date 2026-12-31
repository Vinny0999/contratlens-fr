import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <div style={{ textAlign: 'center', padding: '4rem 1rem', color: '#b0b0b0' }}>
      <h1 style={{ color: '#ffffff', marginBottom: '1rem' }}>Page introuvable</h1>
      <Link to="/" style={{ color: '#00ff9d', fontWeight: 700 }}>Retour à l'accueil</Link>
    </div>
  )
}
