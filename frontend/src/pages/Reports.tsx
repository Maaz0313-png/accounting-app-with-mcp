import { useEffect, useState } from 'react'

interface Line { code: string; account: string; debit: string; credit: string }

export default function Reports() {
  const [lines, setLines] = useState<Line[]>([])
  useEffect(() => {
    fetch('/api/reports/trial-balance/', { credentials: 'same-origin' }).then((response) => response.json()).then((data) => setLines(data.lines ?? []))
  }, [])
  return (
    <div>
      <h1 className="text-2xl font-bold">Reports</h1>
      <p className="text-gray-600">Live trial balance.</p>
      <table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Code</th><th className="p-2 border text-left">Account</th><th className="p-2 border text-left">Debit</th><th className="p-2 border text-left">Credit</th></tr></thead><tbody>{lines.map((line) => <tr key={line.code}><td className="p-2 border">{line.code}</td><td className="p-2 border">{line.account}</td><td className="p-2 border">{line.debit}</td><td className="p-2 border">{line.credit}</td></tr>)}</tbody></table>
    </div>
  )
}