import { useEffect, useState } from 'react'
import {
  Calendar,
  Columns2,
  Eye,
  Loader2,
  Trash2,
  AlertCircle,
  History,
} from 'lucide-react'
import { deleteScanRecord, fetchScanHistory, resolveAssetUrl } from '../api/client'

export default function ScanHistory({ onOpenScan }) {
  const [scans, setScans] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [compareMode, setCompareMode] = useState(false)
  const [earlierId, setEarlierId] = useState('')
  const [newerId, setNewerId] = useState('')

  async function loadHistory() {
    setLoading(true)
    setError('')
    try {
      const data = await fetchScanHistory()
      setScans(data)
      if (data.length >= 2) {
        setNewerId(String(data[0].id))
        setEarlierId(String(data[1].id))
      }
    } catch (err) {
      setError(err.message || 'Failed to load scan history.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  async function handleDelete(scanId) {
    try {
      await deleteScanRecord(scanId)
      const remaining = scans.filter((s) => s.id !== scanId)
      setScans(remaining)
    } catch (err) {
      setError(err.message || 'Could not delete scan.')
    }
  }

  const earlierScan = scans.find((s) => String(s.id) === earlierId)
  const newerScan = scans.find((s) => String(s.id) === newerId)

  if (loading) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 flex items-center justify-center gap-3 text-slate-600">
        <Loader2 className="w-5 h-5 animate-spin text-teal-600" />
        <span className="text-sm font-medium">Loading your scan history...</span>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Patient Scan History &amp; Healing Tracker</h2>
          <p className="text-xs text-slate-500">
            Review past lesion assessments or compare two scans side-by-side over time.
          </p>
        </div>

        {scans.length >= 2 && (
          <button
            type="button"
            onClick={() => setCompareMode((prev) => !prev)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border transition cursor-pointer ${
              compareMode
                ? 'bg-teal-600 text-white border-teal-600'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <Columns2 className="w-4 h-4" />
            {compareMode ? 'Exit Compare Mode' : 'Compare Two Scans'}
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Compare Two Scans Mode */}
      {compareMode && scans.length >= 2 && (
        <div className="bg-white rounded-2xl border border-teal-200 shadow-sm p-6 space-y-5">
          <h3 className="text-sm font-bold uppercase tracking-wider text-teal-700">
            Healing Progress Comparison
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[
              { label: 'Earlier Scan (Baseline)', value: earlierId, setter: setEarlierId, scan: earlierScan },
              { label: 'Newer Scan (Follow-up)', value: newerId, setter: setNewerId, scan: newerScan },
            ].map(({ label, value, setter, scan }) => (
              <div key={label} className="space-y-3">
                <label className="block text-xs font-semibold text-slate-600">{label}</label>
                <select
                  value={value}
                  onChange={(e) => setter(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
                >
                  {scans.map((s) => (
                    <option key={s.id} value={String(s.id)}>
                      #{s.id} — {s.predicted_disease} ({s.top_confidence_percent.toFixed(1)}%) •{' '}
                      {new Date(s.created_at).toLocaleDateString()}
                    </option>
                  ))}
                </select>

                {scan && (
                  <div className="rounded-2xl border border-slate-200 overflow-hidden bg-slate-50">
                    <div className="grid grid-cols-2 bg-slate-900">
                      <img
                        src={resolveAssetUrl(scan.image_url)}
                        alt="Scan"
                        className="w-full h-44 object-contain border-r border-slate-700"
                      />
                      <img
                        src={resolveAssetUrl(scan.heatmap_url)}
                        alt="Heatmap"
                        className="w-full h-44 object-contain"
                      />
                    </div>
                    <div className="p-3.5 flex items-center justify-between">
                      <div>
                        <p className="text-sm font-bold text-slate-900">{scan.predicted_disease}</p>
                        <p className="text-xs text-slate-500">
                          {new Date(scan.created_at).toLocaleString()}
                        </p>
                      </div>
                      <span className="px-2.5 py-1 rounded-full bg-teal-50 text-teal-700 text-xs font-bold">
                        {scan.top_confidence_percent.toFixed(1)}%
                      </span>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Scan History Cards */}
      {scans.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
          <History className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-800">No scans recorded yet</h3>
          <p className="text-xs text-slate-500 mt-1">
            Upload your first skin lesion photo to generate an AI report and care timeline.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {scans.map((scan) => (
            <div
              key={scan.id}
              className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden flex flex-col justify-between hover:border-teal-300 transition"
            >
              <div>
                <div className="relative h-44 bg-slate-900">
                  <img
                    src={resolveAssetUrl(scan.image_url)}
                    alt={scan.predicted_disease}
                    className="w-full h-full object-cover"
                  />
                  <span className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded-full bg-slate-900/80 text-white text-xs font-bold">
                    {scan.top_confidence_percent.toFixed(1)}%
                  </span>
                </div>

                <div className="p-4">
                  <h3 className="text-base font-bold text-slate-900">{scan.predicted_disease}</h3>
                  <div className="mt-1 flex items-center gap-1.5 text-xs text-slate-500">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{new Date(scan.created_at).toLocaleString()}</span>
                  </div>
                  {scan.symptoms?.body_location && (
                    <p className="mt-2 text-xs text-slate-600">
                      Location: <span className="font-medium">{scan.symptoms.body_location}</span>
                    </p>
                  )}
                </div>
              </div>

              <div className="px-4 py-3 bg-slate-50 border-t border-slate-100 flex items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={() => onOpenScan(scan)}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold transition cursor-pointer"
                >
                  <Eye className="w-3.5 h-3.5" />
                  Open Report
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(scan.id)}
                  title="Delete scan"
                  className="p-2 rounded-xl border border-slate-200 text-slate-500 hover:text-rose-600 hover:border-rose-200 hover:bg-rose-50 transition cursor-pointer"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
