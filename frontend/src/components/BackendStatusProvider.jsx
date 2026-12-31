import { useEffect, useState } from 'react'
import api from '../utils/api'
import { BackendStatusContext } from '../utils/backendStatus'
import { API_URL } from '../utils/config'

const CHECK_INTERVAL_MS = 30000

export default function BackendStatusProvider({ children }) {
  const [status, setStatus] = useState({ state: API_URL ? 'checking' : 'demo', info: null })

  useEffect(() => {
    if (!API_URL) return

    let active = true
    const check = async () => {
      try {
        const { data } = await api.get('/status', { timeout: 15000 })
        if (!data.llm || !data.upload) throw new Error('Not a ContratLens backend')
        if (active) setStatus({ state: 'online', info: data })
      } catch {
        if (active) setStatus({ state: 'offline', info: null })
      }
    }
    check()
    const timer = setInterval(check, CHECK_INTERVAL_MS)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [])

  return <BackendStatusContext.Provider value={status}>{children}</BackendStatusContext.Provider>
}
