import { useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Moon,
  Pill,
  Printer,
  ShieldAlert,
  SlidersHorizontal,
  Columns2,
  Sun,
  Sunset,
  ArrowLeft,
} from 'lucide-react'
import { resolveAssetUrl } from '../api/client'

export default function DiagnosisResult({ scan, onNewScan }) {
  const [viewMode, setViewMode] = useState('slider') // 'slider' | 'side-by-side' | 'overlay'
  const [splitPercent, setSplitPercent] = useState(50)
  const [overlayOpacity, setOverlayOpacity] = useState(65)

  if (!scan) return null

  const originalUrl = resolveAssetUrl(scan.image_url)
  const heatmapUrl = resolveAssetUrl(scan.heatmap_url)
  const plan = scan.treatment_plan
  const isContagious = plan?.overview?.is_contagious

  const scheduleSlots = [
    {
      key: 'morning',
      title: 'Morning Routine',
      icon: Sun,
      accent: 'text-amber-600 bg-amber-50 border-amber-200',
      slot: plan?.daily_schedule?.morning,
    },
    {
      key: 'afternoon',
      title: 'Afternoon Care',
      icon: Sunset,
      accent: 'text-sky-600 bg-sky-50 border-sky-200',
      slot: plan?.daily_schedule?.afternoon,
    },
    {
      key: 'night',
      title: 'Night Protocol',
      icon: Moon,
      accent: 'text-indigo-600 bg-indigo-50 border-indigo-200',
      slot: plan?.daily_schedule?.night,
    },
  ]

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onNewScan}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-300 bg-white text-slate-700 text-sm font-semibold hover:bg-slate-50 transition cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          New Skin Scan
        </button>

        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold shadow-sm transition cursor-pointer"
        >
          <Printer className="w-4 h-4" />
          Print / Save Doctor Report
        </button>
      </div>

      {/* Print-only Header */}
      <div className="hidden print-only border-b border-slate-300 pb-3 mb-4">
        <h1 className="text-xl font-bold text-slate-900">DermaLens AI — Clinical Lesion Report</h1>
        <p className="text-xs text-slate-600">
          Scan ID #{scan.id} • Captured {new Date(scan.created_at).toLocaleString()}
        </p>
      </div>

      {/* Low Confidence Retake Banner */}
      {scan.low_confidence_warning && (
        <div className="rounded-2xl border border-amber-300 bg-amber-50 px-5 py-4 flex items-start gap-3 print-break-avoid">
          <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-bold text-amber-900">
              Low Confidence Assessment ({scan.top_confidence_percent.toFixed(1)}%)
            </h3>
            <p className="text-xs text-amber-800 mt-0.5">
              Model confidence is below 60%. Consider retaking the photo in bright, even daylight
              with sharp focus on the lesion border, and confirm with a dermatologist.
            </p>
          </div>
        </div>
      )}

      {/* Main Grid: Differential Diagnosis + Grad-CAM++ Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Top-3 Differential Diagnosis Card */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 shadow-sm p-6 print-shadow-none print-break-avoid flex flex-col justify-between">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-teal-700 bg-teal-50 border border-teal-200 px-2.5 py-1 rounded-full">
                Primary AI Assessment
              </span>
              <span
                className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${
                  isContagious
                    ? 'bg-rose-50 text-rose-700 border-rose-200'
                    : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                }`}
              >
                {isContagious ? 'Contagious — Take Precautions' : 'Non-Contagious'}
              </span>
            </div>

            <div className="flex items-baseline justify-between gap-3 mt-2">
              <h2 className="text-2xl font-extrabold text-slate-900">{scan.predicted_disease}</h2>
              <span className="text-lg font-bold text-teal-700">
                {scan.top_confidence_percent.toFixed(1)}%
              </span>
            </div>

            <p className="mt-2.5 text-sm text-slate-600 leading-relaxed">
              {plan?.overview?.summary}
            </p>

            {/* Top-3 Probability Bars */}
            <div className="mt-6">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
                Top-3 Differential Probabilities
              </h3>
              <div className="space-y-3">
                {scan.top_3_predictions.map((item, idx) => (
                  <div key={item.disease}>
                    <div className="flex justify-between text-xs font-semibold mb-1">
                      <span className={idx === 0 ? 'text-slate-900' : 'text-slate-600'}>
                        {idx + 1}. {item.disease}
                      </span>
                      <span className={idx === 0 ? 'text-teal-700' : 'text-slate-500'}>
                        {item.confidence_percent.toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          idx === 0 ? 'bg-teal-600' : idx === 1 ? 'bg-slate-400' : 'bg-slate-300'
                        }`}
                        style={{ width: `${Math.min(item.confidence_percent, 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Recorded Symptoms Summary */}
          <div className="mt-6 pt-4 border-t border-slate-100">
            <p className="text-xs font-semibold text-slate-500 mb-2">Recorded Symptom Context</p>
            <div className="flex flex-wrap gap-1.5 text-xs">
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 capitalize">
                Itch: {scan.symptoms?.itch_level}
              </span>
              {scan.symptoms?.night_itching && (
                <span className="px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700">
                  Night Itching
                </span>
              )}
              {scan.symptoms?.ring_shaped_border && (
                <span className="px-2.5 py-1 rounded-lg bg-amber-50 text-amber-700">
                  Ring Border
                </span>
              )}
              {scan.symptoms?.duration_days != null && (
                <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700">
                  {scan.symptoms.duration_days} days
                </span>
              )}
              {scan.symptoms?.body_location && (
                <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700">
                  {scan.symptoms.body_location}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Interactive Original vs. Grad-CAM++ Heatmap Comparison */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 shadow-sm p-6 print-shadow-none print-break-avoid">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <h3 className="text-lg font-bold text-slate-900">
                Grad-CAM++ Visual Explainability
              </h3>
              <p className="text-xs text-slate-500">
                Inspect where EfficientNet-B0 focused to classify the lesion.
              </p>
            </div>

            <div className="no-print inline-flex rounded-xl bg-slate-100 p-1 gap-1">
              <button
                type="button"
                onClick={() => setViewMode('slider')}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  viewMode === 'slider' ? 'bg-white text-teal-700 shadow-sm' : 'text-slate-600'
                }`}
              >
                <SlidersHorizontal className="w-3.5 h-3.5" />
                Split Slider
              </button>
              <button
                type="button"
                onClick={() => setViewMode('side-by-side')}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  viewMode === 'side-by-side'
                    ? 'bg-white text-teal-700 shadow-sm'
                    : 'text-slate-600'
                }`}
              >
                <Columns2 className="w-3.5 h-3.5" />
                Side-by-Side
              </button>
              <button
                type="button"
                onClick={() => setViewMode('overlay')}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  viewMode === 'overlay' ? 'bg-white text-teal-700 shadow-sm' : 'text-slate-600'
                }`}
              >
                <Layers className="w-3.5 h-3.5" />
                Opacity
              </button>
            </div>
          </div>

          {viewMode === 'slider' && (
            <div className="space-y-3">
              <div className="relative w-full h-[300px] sm:h-[340px] rounded-2xl overflow-hidden border border-slate-200 bg-slate-900 select-none">
                {/* Base: Grad-CAM++ Heatmap */}
                <img
                  src={heatmapUrl}
                  alt="Grad-CAM++ Heatmap"
                  className="absolute inset-0 w-full h-full object-contain"
                />
                {/* Clipped Top: Original Image */}
                <div
                  className="absolute inset-0 overflow-hidden"
                  style={{ clipPath: `inset(0 ${100 - splitPercent}% 0 0)` }}
                >
                  <img
                    src={originalUrl}
                    alt="Original Lesion"
                    className="w-full h-full object-contain bg-slate-900"
                  />
                </div>
                {/* Divider Line */}
                <div
                  className="absolute top-0 bottom-0 w-0.5 bg-white shadow-md pointer-events-none"
                  style={{ left: `${splitPercent}%` }}
                >
                  <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-7 h-7 rounded-full bg-white text-teal-700 shadow-lg flex items-center justify-center text-xs font-bold">
                    ↔
                  </div>
                </div>
                <span className="absolute top-3 left-3 px-2.5 py-1 rounded-full bg-slate-900/75 text-white text-xs font-semibold">
                  Original
                </span>
                <span className="absolute top-3 right-3 px-2.5 py-1 rounded-full bg-teal-700/85 text-white text-xs font-semibold">
                  Grad-CAM++
                </span>
              </div>

              <div className="no-print flex items-center gap-3">
                <span className="text-xs font-medium text-slate-500">Original</span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={splitPercent}
                  onChange={(e) => setSplitPercent(Number(e.target.value))}
                  className="flex-1 accent-teal-600 cursor-pointer"
                />
                <span className="text-xs font-medium text-slate-500">Heatmap</span>
              </div>
            </div>
          )}

          {viewMode === 'side-by-side' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-900">
                <img src={originalUrl} alt="Original Lesion" className="w-full h-64 object-contain" />
                <div className="px-3 py-2 bg-slate-50 border-t border-slate-200 text-xs font-semibold text-slate-700 text-center">
                  Original Uploaded Photo
                </div>
              </div>
              <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-900">
                <img
                  src={heatmapUrl}
                  alt="Grad-CAM++ Heatmap"
                  className="w-full h-64 object-contain"
                />
                <div className="px-3 py-2 bg-slate-50 border-t border-slate-200 text-xs font-semibold text-teal-700 text-center">
                  Grad-CAM++ Attention Map
                </div>
              </div>
            </div>
          )}

          {viewMode === 'overlay' && (
            <div className="space-y-3">
              <div className="relative w-full h-[300px] sm:h-[340px] rounded-2xl overflow-hidden border border-slate-200 bg-slate-900">
                <img
                  src={originalUrl}
                  alt="Original Lesion"
                  className="absolute inset-0 w-full h-full object-contain"
                />
                <img
                  src={heatmapUrl}
                  alt="Grad-CAM++ Overlay"
                  className="absolute inset-0 w-full h-full object-contain transition-opacity"
                  style={{ opacity: overlayOpacity / 100 }}
                />
              </div>
              <div className="no-print flex items-center gap-3">
                <span className="text-xs font-medium text-slate-500">Heatmap Opacity</span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={overlayOpacity}
                  onChange={(e) => setOverlayOpacity(Number(e.target.value))}
                  className="flex-1 accent-teal-600 cursor-pointer"
                />
                <span className="text-xs font-semibold text-slate-700 w-10 text-right">
                  {overlayOpacity}%
                </span>
              </div>
            </div>
          )}

          {/* Color-Scale Legend */}
          <div className="mt-4 rounded-xl bg-slate-50 border border-slate-200/80 p-3 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-xs text-slate-600">
              <span className="font-semibold text-slate-800">Attention Scale:</span>
              <span>Low</span>
              <div className="w-28 h-2.5 rounded-full bg-gradient-to-r from-blue-600 via-emerald-400 via-yellow-400 to-red-600" />
              <span>High</span>
            </div>
            <p className="text-xs text-slate-500">
              Red/yellow regions contributed most strongly to the model prediction.
            </p>
          </div>
        </div>
      </div>

      {/* Chronotherapeutic Cure & Medication Timing Timeline */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 print-shadow-none print-break-avoid">
        <div className="flex items-center gap-2.5 mb-5">
          <div className="p-2 rounded-xl bg-teal-50 text-teal-700">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900">
              Chronotherapeutic Care &amp; Medication Timing Timeline
            </h3>
            <p className="text-xs text-slate-500">
              Structured Morning → Afternoon → Night care schedule tailored for{' '}
              <span className="font-semibold text-slate-700">{scan.predicted_disease}</span>.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {scheduleSlots.map(({ key, title, icon: Icon, accent, slot }) => (
            <div
              key={key}
              className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 flex flex-col"
            >
              <div className="flex items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <div className={`p-2 rounded-xl border ${accent}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <h4 className="font-bold text-sm text-slate-900">{title}</h4>
                </div>
                <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white border border-slate-200 text-slate-600">
                  {slot?.time_window}
                </span>
              </div>
              <ul className="space-y-2 text-xs text-slate-700 leading-relaxed">
                {slot?.steps?.map((step, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-teal-600 shrink-0 mt-0.5" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Recommended Actives & Precautions */}
        <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-teal-200/80 bg-teal-50/40 p-4">
            <div className="flex items-center gap-2 mb-2.5">
              <Pill className="w-4 h-4 text-teal-700" />
              <h4 className="text-sm font-bold text-slate-900">
                Recommended Actives &amp; Supportive Care
              </h4>
            </div>
            <ul className="space-y-1.5 text-xs text-slate-700">
              {plan?.recommended_actives_and_care?.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-teal-600 font-bold">•</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center gap-2 mb-2.5">
              <ShieldAlert className="w-4 h-4 text-amber-600" />
              <h4 className="text-sm font-bold text-slate-900">Precautions &amp; Triggers to Avoid</h4>
            </div>
            <ul className="space-y-1.5 text-xs text-slate-700">
              {plan?.precautions_and_triggers?.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-amber-600 font-bold">•</span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* Clinical Escalation & Mandatory Disclaimer */}
      <div className="rounded-2xl border border-rose-200 bg-rose-50/80 p-5 print-break-avoid">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
          <div>
            <h4 className="text-sm font-bold text-rose-900">
              When to Seek Prompt Medical Care &amp; Clinical Disclaimer
            </h4>
            <p className="text-xs text-rose-800 mt-1 leading-relaxed">
              {plan?.doctor_escalation_warning}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
