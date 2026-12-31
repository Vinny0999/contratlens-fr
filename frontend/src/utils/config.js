// Set in .env.development, .env.production or the host's environment variables.
// Vite inlines these values at build time: changing them requires a rebuild.

// Backend address, without /api/v1. Empty: no backend, the site is a demo.
export const API_URL = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

export const GITHUB_URL = (import.meta.env.VITE_GITHUB_URL || '').trim()
