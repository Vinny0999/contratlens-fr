import { createContext, useContext } from 'react'

// { state: 'checking' | 'demo' | 'offline' | 'online', info: GET /status or null }
export const BackendStatusContext = createContext({ state: 'checking', info: null })

export const useBackendStatus = () => useContext(BackendStatusContext)
