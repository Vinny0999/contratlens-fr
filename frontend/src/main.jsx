import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import BackendStatusProvider from './components/BackendStatusProvider.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <BackendStatusProvider>
        <App />
      </BackendStatusProvider>
    </BrowserRouter>
  </React.StrictMode>,
)
