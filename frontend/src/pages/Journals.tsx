import { useEffect, useState } from 'react'

interface Journal { id: number; number: string; date: string; narration: string; status: string }

export default function Journals() {
  const [rows, setRows] = useState<Journal[]>([])
  const [error, setError] = useState('')
  useEffect(() => {
    fetch('/api/journals/', { credentials: 'same-origin' })
      .then(async (response) => response.ok ? response.json() : Promise.reject(await response.text()))
      .then((data) => setRows(data.journals ?? []))
      .catch((reason) => setError(String(reason)))
  }, [])
  return <div><h1 className="text-2xl font-bold">Journals</h1><p className="text-gray-600">Manual journals: draft, submitted, approved, posted, reversed.</p>{error && <p className="mt-4 text-red-600">{error}</p>}<table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Number</th><th className="p-2 border text-left">Date</th><th className="p-2 border text-left">Narration</th><th className="p-2 border text-left">Status</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td className="p-2 border">{row.number}</td><td className="p-2 border">{row.date}</td><td className="p-2 border">{row.narration}</td><td className="p-2 border">{row.status}</td></tr>)}</tbody></table></div>
}