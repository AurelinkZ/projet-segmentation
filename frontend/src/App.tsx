import { useState, useEffect } from 'react'
import axios from 'axios'

interface HelloResponse {
  message: string
  date: string
}

interface StateData {
  count: number
  message: string
}

function App() {
  const [data, setData] = useState<HelloResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [serverState, setServerState] = useState<StateData | null>(null)
  const [inputText, setInputText] = useState<string>("")

  useEffect(() => {
    const fetchInitialState = async () => {
      const response = await axios.get<StateData>('/api/state')
      setServerState(response.data)
      setInputText(response.data.message)
    }
    fetchInitialState()
  }, [])

  const handleUpdateMessage = async () => {
    try {
      setError(null)
      const response = await axios.post<StateData>('/api/state/message', inputText, {
        headers: {
          'Content-Type': 'text/plain',
        },
      })
      setServerState(response.data)
    } catch (error) {
      console.error(error)
      setError("Impossible de mettre à jour le message")
    }
  }

  const fetchHelloWorld = async () => {
    try {
      setError(null)
      const response = await axios.get<HelloResponse>('/api/hello_world')
      setData(response.data)
    } catch (err) {
      console.error(err)
      setError("Impossible de contacter le serveur FastAPI")
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-white flex flex-col items-center justify-center p-6">
      <h1 className="text-3xl font-bold mb-6 text-indigo-400">
        YOLO Segmentation App
      </h1>

      <button
        onClick={fetchHelloWorld}
        className="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 rounded-lg font-medium transition cursor-pointer"
      >
        Tester la connexion Backend
      </button>

      {/* Affichage conditionnel de l'erreur */}
      {error && <p className="mt-4 text-red-400">{error}</p>}

      {/* Affichage conditionnel du résultat JSON */}
      {data && (
        <div className="mt-6 p-4 bg-slate-800 border border-slate-700 rounded-lg text-center">
          <p className="text-lg font-semibold">{data.message}</p>
          <p className="text-sm text-slate-400 mt-1">Reçu à : {data.date}</p>
        </div>
      )}

      <div className="mt-8 w-full max-w-md">
        <h2 className="text-2xl font-semibold mb-4 text-indigo-400">État du serveur</h2>
        {serverState ? (
          <div className="p-4 bg-slate-800 border border-slate-700 rounded-lg">
            <p className="mb-2">Nombre de messages : {serverState.count}</p>
            <p className="mb-4">Message actuel : {serverState.message}</p>

            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              className="w-full p-2 mb-4 rounded-lg bg-slate-700 border border-slate-600 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <button
              onClick={handleUpdateMessage}
              className="w-full px-6 py-3 bg-indigo-600 hover:bg-indigo-500 rounded-lg font-medium transition cursor-pointer"
            >
              Mettre à jour le message
            </button>
          </div>
        ) : (
          <p>Chargement de l'état du serveur...</p>
        )}
      </div>
    </div>
  )
}

export default App