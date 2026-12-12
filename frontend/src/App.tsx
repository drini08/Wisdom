import { Navigate, Route, Routes } from 'react-router-dom'
import { CredentialDetailPage } from './pages/CredentialDetailPage'
import { CredentialsPage } from './pages/CredentialsPage'
import { HomePage } from './pages/HomePage'
import { IssueCredentialPage } from './pages/IssueCredentialPage'
import { PassportPage } from './pages/PassportPage'
import { VerifyPage } from './pages/VerifyPage'
import { SharedVerificationPage } from './pages/SharedVerificationPage'

export default function App() {
  return <Routes>
    <Route path="/" element={<HomePage />} />
    <Route path="/credentials" element={<CredentialsPage />} />
    <Route path="/credentials/new" element={<IssueCredentialPage />} />
    <Route path="/institutions" element={<Navigate to="/credentials/new" replace />} />
    <Route path="/passport" element={<PassportPage />} />
    <Route path="/credentials/:identifier" element={<CredentialDetailPage />} />
    <Route path="/intelligence" element={<Navigate to="/passport" replace />} />
    <Route path="/opportunities" element={<Navigate to="/verify" replace />} />
    <Route path="/verify" element={<VerifyPage />} />
    <Route path="/verify/:identifier" element={<VerifyPage />} />
    <Route path="/share/:token" element={<SharedVerificationPage />} />
  </Routes>
}

