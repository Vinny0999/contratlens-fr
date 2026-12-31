import { useEffect, useState } from 'react'
import api from './api'

// The file name of a document, or its id until it is known
export function useDocumentName(documentId) {
  const [name, setName] = useState(null)

  useEffect(() => {
    setName(null)
    if (!documentId) return
    let active = true
    api.get(`/documents/${documentId}`)
      .then(({ data }) => active && setName(data.filename))
      .catch(() => {})
    return () => { active = false }
  }, [documentId])

  return name || documentId
}
