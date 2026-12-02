import { useState } from 'react'
import { Activity, History, LogOut, PlusCircle, Sparkles, UserCheck } from 'lucide-react'
import { clearAuthSession, getStoredToken, getStoredUser } from './api/client'
import AuthView from './components/AuthView'
import ScanUploader from './components/ScanUploader'
import DiagnosisResult from './components/DiagnosisResult'
import ScanHistory from './components/ScanHistory'

export default function App() {
  const [user, setUser] = useState(() => (getStoredToken() ? getStoredUser() : null))
  const [activeTab, setActiveTab] = useState('upload') // 'upload' | 'result' | 'history'
  const [activeScan, setActiveScan] = useState(null)

  function handleAuthSuccess(authenticatedUser) {
    setUser(authenticatedUser)
    setActiveTab('upload')
  }

  function handleLogout() {
    clearAuthSession()
    setUser(null)
    setActiveScan(null)
    setActiveTab('upload')
  }

  function handleScanComplete(scanResult) {
    setActiveScan(scanResult)
    setActiveTab('result')
  }

  function handleOpenHistoricalScan(scanRecord) {
    setActiveScan(scanRecord)
    setActiveTab('result')
  }

  if (!user) {
    return <AuthView onAuthSuccess={handleAuthSuccess} />
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navigation */}
      <header className="no-print sticky top-0 z-30 bg-white/90 backdrop-blur-md border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <span className="text-base font-extrabold text-slate-900 tracking-tight">
                DermaLens AI
              </span>
              <span className="hidden sm:inline-block ml-2 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
                EfficientNet-B0 + Grad-CAM++
              </span>
            </div>
          </div>

          <nav className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setActiveTab('upload')}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold transition cursor-pointer ${
                activeTab === 'upload'
                  ? 'bg-teal-50 text-teal-700 border border-teal-200'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              <PlusCircle className="w-4 h-4" />
              New Scan
            </button>

            {activeScan && (
              <button
                type="button"
                onClick={() => setActiveTab('result')}
                className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold transition cursor-pointer ${
                  activeTab === 'result'
                    ? 'bg-teal-50 text-teal-700 border border-teal-200'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <Activity className="w-4 h-4" />
                Report
              </button>
            )}

            <button
              type="button"
              onClick={() => setActiveTab('history')}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold transition cursor-pointer ${
                activeTab === 'history'
                  ? 'bg-teal-50 text-teal-700 border border-teal-200'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              <History className="w-4 h-4" />
              History
            </button>
          </nav>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-1.5 text-xs font-medium text-slate-600 bg-slate-100 px-3 py-1.5 rounded-full">
              <UserCheck className="w-3.5 h-3.5 text-teal-600" />
              <span>{user.full_name}</span>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign Out"
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:text-rose-600 hover:border-rose-200 hover:bg-rose-50 transition cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {activeTab === 'upload' && <ScanUploader onScanComplete={handleScanComplete} />}
        {activeTab === 'result' && (
          <DiagnosisResult scan={activeScan} onNewScan={() => setActiveTab('upload')} />
        )}
        {activeTab === 'history' && <ScanHistory onOpenScan={handleOpenHistoricalScan} />}
      </main>
    </div>
  )
}
