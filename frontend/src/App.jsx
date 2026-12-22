
import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [apiStatus, setApiStatus] = useState('Checking...')
  const [message, setMessage] = useState('Connecting to Django...')

  useEffect(() => {
    fetch('/api/health/')
      .then((response) => {
        if (!response.ok) {
          throw new Error('API connection failed')
        }
        return response.json()
      })
      .then((data) => {
        setApiStatus('Connected')
        setMessage(data.message)
      })
      .catch(() => {
        setApiStatus('Disconnected')
        setMessage('Could not connect to Django API.')
      })
  }, [])

  return (
    <main className="app">
      <div className="dashboard-card">
        <h1>Smart Case Management</h1>
        <p>Full-stack application dashboard</p>

        <div className="status">
          <span className={apiStatus === 'Connected' ? 'dot online' : 'dot offline'} />
          API Status: {apiStatus}
        </div>

        <p className="message">{message}</p>
      </div>
    </main>
  )
}

export default App
