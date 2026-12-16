import { useEffect, useState } from 'react'
import axios from 'axios'

// What the backend sends back for an image.
interface Stat {
  class: string
  count: number
  confidence: number
}
interface PredictResult {
  image: string // base64 JPEG, ready to put in <img src>
  stats: Stat[]
  time_ms: number
}

function App() {
  const [models, setModels] = useState<string[]>([])
  const [model, setModel] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<PredictResult | null>(null)
  const [streamUrl, setStreamUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // On page load, ask the backend which models are available.
  useEffect(() => {
    axios
      .get<string[]>('/api/models')
      .then((res) => {
        setModels(res.data)
        setModel(res.data[0])
      })
      .catch(() => setError('Impossible de contacter le backend'))
  }, [])

  const run = async () => {
    if (!file) return
    setError(null)
    setResult(null)
    setStreamUrl(null)
    setLoading(true)

    const form = new FormData()
    form.append('file', file)

    try {
      if (file.type.startsWith('video/')) {
        // Videos: upload once, then the <img> below reads the segmented stream.
        const res = await axios.post<{ id: string }>('/api/video', form)
        setStreamUrl(`/api/video/${res.data.id}/stream?model=${encodeURIComponent(model)}`)
      } else {
        // Images: one request, we get the result image + stats back.
        form.append('model', model)
        const res = await axios.post<PredictResult>('/api/predict', form)
        setResult(res.data)
      }
    } catch {
      setError('Erreur pendant la segmentation')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-white text-black flex flex-col items-center p-8 gap-6">
      <h1 className="text-2xl">Segmentation YOLO</h1>

      {/* Controls: model choice, file picker, run button */}
      <div className="flex flex-wrap gap-3 items-center justify-center">
        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          className="p-1 border border-black"
        >
          {models.map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>

        <input
          type="file"
          accept="image/*,video/*"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="file:mr-3 file:px-3 file:py-1 file:border file:border-black file:bg-white"
        />

        <button
          onClick={run}
          disabled={!file || loading}
          className="px-3 py-1 border border-black disabled:opacity-40 cursor-pointer"
        >
          {loading ? 'En cours...' : 'Segmenter'}
        </button>
      </div>

      {error && <p className="text-red-600">{error}</p>}

      {/* Video result: the browser keeps replacing this image with new frames */}
      {streamUrl && <img src={streamUrl} className="max-w-4xl w-full" />}

      {/* Image result: annotated picture + small stats table */}
      {result && (
        <div className="flex flex-col lg:flex-row gap-6 items-start">
          <img src={result.image} className="max-w-3xl w-full" />
          <div className="min-w-64">
            <p className="text-sm mb-3">Inférence : {result.time_ms} ms</p>
            {result.stats.length === 0 ? (
              <p>Aucun objet détecté</p>
            ) : (
              <table className="w-full text-left">
                <thead className="text-sm">
                  <tr>
                    <th>Classe</th>
                    <th>Nb</th>
                    <th>Conf.</th>
                  </tr>
                </thead>
                <tbody>
                  {result.stats.map((s) => (
                    <tr key={s.class}>
                      <td>{s.class}</td>
                      <td>{s.count}</td>
                      <td>{Math.round(s.confidence * 100)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default App
