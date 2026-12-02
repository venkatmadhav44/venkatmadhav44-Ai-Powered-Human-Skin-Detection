import { useRef, useState } from 'react'
import {
  Camera,
  Upload,
  Sparkles,
  Loader2,
  Sun,
  Focus,
  X,
  AlertCircle,
} from 'lucide-react'
import { analyzeSkinScan } from '../api/client'

const DURATION_PRESETS = [
  { label: '1–3 days', days: 2 },
  { label: '1 week', days: 7 },
  { label: '2+ weeks', days: 14 },
  { label: '1+ month', days: 30 },
]

const BODY_LOCATIONS = [
  'Face / Scalp',
  'Hands / Wrists',
  'Arms / Legs',
  'Torso / Back',
  'Neck / Folds',
  'Other',
]

export default function ScanUploader({ onScanComplete }) {
  const fileInputRef = useRef(null)
  const cameraInputRef = useRef(null)

  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [isDragging, setIsDragging] = useState(false)

  const [itchLevel, setItchLevel] = useState('mild')
  const [nightItching, setNightItching] = useState(false)
  const [ringShapedBorder, setRingShapedBorder] = useState(false)
  const [durationDays, setDurationDays] = useState(7)
  const [bodyLocation, setBodyLocation] = useState('Arms / Legs')

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function handleFileSelection(file) {
    if (!file) return
    const validTypes = ['image/jpeg', 'image/png', 'image/webp']
    if (!validTypes.includes(file.type)) {
      setError('Please upload a JPG, PNG, or WEBP image.')
      return
    }
    setError('')
    setSelectedFile(file)
    setPreviewUrl(URL.createObjectURL(file))
  }

  function clearImage() {
    setSelectedFile(null)
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl('')
  }

  function handleDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    handleFileSelection(file)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!selectedFile) {
      setError('Please select or capture a skin lesion photo first.')
      return
    }
    setError('')
    setLoading(true)

    try {
      const result = await analyzeSkinScan(selectedFile, {
        itch_level: itchLevel,
        night_itching: nightItching,
        ring_shaped_border: ringShapedBorder,
        duration_days: durationDays === '' ? null : Number(durationDays),
        body_location: bodyLocation,
      })
      onScanComplete(result)
    } catch (err) {
      setError(err.message || 'Analysis failed. Please ensure the backend server is running.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left: Image Upload & Camera */}
      <div className="lg:col-span-6 bg-white rounded-2xl border border-slate-200 shadow-sm p-6 flex flex-col">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">1. Upload Skin Lesion Photo</h2>
            <p className="text-xs text-slate-500">
              Supports JPG, PNG, or WEBP. Hair &amp; flash bias are cleaned automatically.
            </p>
          </div>
        </div>

        {!previewUrl ? (
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`flex-1 min-h-[280px] border-2 border-dashed rounded-2xl flex flex-col items-center justify-center p-6 text-center cursor-pointer transition ${
              isDragging
                ? 'border-teal-500 bg-teal-50/70'
                : 'border-slate-300 hover:border-teal-400 hover:bg-slate-50/70'
            }`}
          >
            <div className="w-14 h-14 rounded-2xl bg-teal-50 text-teal-600 flex items-center justify-center mb-3">
              <Upload className="w-7 h-7" />
            </div>
            <p className="text-sm font-semibold text-slate-800">
              Drag &amp; drop a close-up photo here, or click to browse
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Recommended: 15–20 cm distance in even daylight
            </p>

            <div className="mt-5 flex flex-wrap items-center justify-center gap-2.5">
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation()
                  fileInputRef.current?.click()
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 text-white text-xs font-semibold hover:bg-teal-700 transition"
              >
                <Upload className="w-3.5 h-3.5" />
                Choose File
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation()
                  cameraInputRef.current?.click()
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 text-slate-700 text-xs font-semibold hover:bg-slate-200 transition"
              >
                <Camera className="w-3.5 h-3.5" />
                Use Camera
              </button>
            </div>
          </div>
        ) : (
          <div className="relative flex-1 min-h-[280px] rounded-2xl overflow-hidden border border-slate-200 bg-slate-900 flex items-center justify-center">
            <img
              src={previewUrl}
              alt="Lesion preview"
              className="max-h-[340px] w-full object-contain"
            />
            <button
              type="button"
              onClick={clearImage}
              title="Remove image"
              className="absolute top-3 right-3 p-2 rounded-full bg-slate-900/75 text-white hover:bg-slate-900 transition"
            >
              <X className="w-4 h-4" />
            </button>
            <div className="absolute bottom-3 left-3 px-3 py-1 rounded-full bg-slate-900/75 text-white text-xs font-medium">
              {selectedFile?.name}
            </div>
          </div>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(e) => handleFileSelection(e.target.files?.[0])}
        />
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="hidden"
          onChange={(e) => handleFileSelection(e.target.files?.[0])}
        />

        <div className="mt-4 grid grid-cols-2 gap-3">
          <div className="flex items-start gap-2 rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <Sun className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
            <p className="text-xs text-slate-600">
              <span className="font-semibold text-slate-800">Even lighting:</span> Avoid harsh
              direct flash glare.
            </p>
          </div>
          <div className="flex items-start gap-2 rounded-xl bg-slate-50 border border-slate-200/80 p-3">
            <Focus className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
            <p className="text-xs text-slate-600">
              <span className="font-semibold text-slate-800">Sharp focus:</span> Center the
              lesion border clearly.
            </p>
          </div>
        </div>
      </div>

      {/* Right: 5-Field Clinical Symptom Intake */}
      <div className="lg:col-span-6 bg-white rounded-2xl border border-slate-200 shadow-sm p-6 flex flex-col justify-between">
        <div className="space-y-5">
          <div>
            <h2 className="text-lg font-bold text-slate-900">2. Clinical Symptom Intake</h2>
            <p className="text-xs text-slate-500">
              Combines with EfficientNet-B0 visual features to separate overlapping conditions.
            </p>
          </div>

          {/* 1. Itch Level */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-2">
              Itch Intensity
            </label>
            <div className="grid grid-cols-3 gap-2">
              {['none', 'mild', 'severe'].map((level) => (
                <button
                  key={level}
                  type="button"
                  onClick={() => setItchLevel(level)}
                  className={`py-2 px-3 rounded-xl text-sm font-semibold capitalize border transition cursor-pointer ${
                    itchLevel === level
                      ? 'bg-teal-600 text-white border-teal-600 shadow-sm'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  {level}
                </button>
              ))}
            </div>
          </div>

          {/* 2 & 3. Toggle Switches */}
          <div className="space-y-3">
            <label className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 cursor-pointer">
              <div>
                <p className="text-sm font-semibold text-slate-800">Worse itching at night?</p>
                <p className="text-xs text-slate-500">
                  Helps distinguish nocturnal pruritus (e.g., Scabies)
                </p>
              </div>
              <input
                type="checkbox"
                checked={nightItching}
                onChange={(e) => setNightItching(e.target.checked)}
                className="w-5 h-5 accent-teal-600 rounded cursor-pointer"
              />
            </label>

            <label className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 cursor-pointer">
              <div>
                <p className="text-sm font-semibold text-slate-800">
                  Circular / ring-shaped raised border?
                </p>
                <p className="text-xs text-slate-500">
                  Classic annular margin seen in fungal infections
                </p>
              </div>
              <input
                type="checkbox"
                checked={ringShapedBorder}
                onChange={(e) => setRingShapedBorder(e.target.checked)}
                className="w-5 h-5 accent-teal-600 rounded cursor-pointer"
              />
            </label>
          </div>

          {/* 4. Duration Days */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                Symptom Duration (Days)
              </label>
              <input
                type="number"
                min={0}
                max={3650}
                value={durationDays}
                onChange={(e) => setDurationDays(e.target.value)}
                className="w-24 px-2.5 py-1 text-sm font-semibold text-right border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
              />
            </div>
            <div className="grid grid-cols-4 gap-2">
              {DURATION_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => setDurationDays(preset.days)}
                  className={`py-1.5 px-2 rounded-lg text-xs font-semibold border transition cursor-pointer ${
                    Number(durationDays) === preset.days
                      ? 'bg-teal-50 text-teal-700 border-teal-400'
                      : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          {/* 5. Body Location */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-2">
              Body Location
            </label>
            <select
              value={bodyLocation}
              onChange={(e) => setBodyLocation(e.target.value)}
              className="w-full px-3.5 py-2.5 text-sm border border-slate-300 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              {BODY_LOCATIONS.map((loc) => (
                <option key={loc} value={loc}>
                  {loc}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-6">
          {error && (
            <div className="mb-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2.5 py-3.5 px-5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:bg-teal-400 text-white font-semibold text-sm shadow-md shadow-teal-600/20 transition cursor-pointer"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Analyzing skin texture &amp; generating Grad-CAM++ heatmap...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Run AI Diagnosis &amp; Care Plan</span>
              </>
            )}
          </button>
        </div>
      </div>
    </form>
  )
}
