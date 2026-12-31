import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import HomePage from './pages/HomePage'
import UploadPage from './pages/UploadPage'
import DocumentsPage from './pages/DocumentsPage'
import ChatPage from './pages/ChatPage'
import AnalysisPage from './pages/AnalysisPage'
import NotFoundPage from './pages/NotFoundPage'
import { useBreakpoints } from './utils/responsive'

function App() {
  useBreakpoints()

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        {/* Different keys: going from one document to all of them starts a new conversation */}
        <Route path="/chat" element={<ChatPage key="kb" />} />
        <Route path="/chat/:documentId" element={<ChatPage key="document" />} />
        <Route path="/analysis/:documentId" element={<AnalysisPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Layout>
  )
}

export default App
