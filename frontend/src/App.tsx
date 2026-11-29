import { Route, Routes } from 'react-router-dom'
import { CredentialDetailPage } from './pages/CredentialDetailPage'
import { CredentialsPage } from './pages/CredentialsPage'
import { HomePage } from './pages/HomePage'
import { IntelligencePage } from './pages/IntelligencePage'
import { IssueCredentialPage } from './pages/IssueCredentialPage'
import { OpportunitiesPage } from './pages/OpportunitiesPage'
import { VerifyPage } from './pages/VerifyPage'

export default function App() {
  return <Routes>
    <Route path="/" element={<HomePage />} />
    <Route path="/credentials" element={<CredentialsPage />} />
    <Route path="/credentials/new" element={<IssueCredentialPage />} />
    <Route path="/credentials/:identifier" element={<CredentialDetailPage />} />
    <Route path="/intelligence" element={<IntelligencePage />} />
    <Route path="/opportunities" element={<OpportunitiesPage />} />
    <Route path="/verify" element={<VerifyPage />} />
    <Route path="/verify/:identifier" element={<VerifyPage />} />
  </Routes>
}

