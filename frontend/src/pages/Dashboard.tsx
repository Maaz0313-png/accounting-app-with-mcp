import { useEffect, useState } from 'react'

export default function Dashboard({ org }: { org?: string }) {
  const [totals, setTotals] = useState({ debit: '0', credit: '0' })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('/api/reports/trial-balance/', { credentials: 'same-origin' })
      .then((response) => response.ok ? response.json() : Promise.reject(response.status))
      .then((data) => setTotals({ debit: data.total_debit, credit: data.total_credit }))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div>
      <h1 className="text-2xl font-bold">Dashboard</h1>
      <p className="text-gray-600">{org ? `Organization: ${org}` : 'No organization selected'}</p>
      <div className="mt-4 grid grid-cols-2 md:cols-4 gap-4">
        {[['Total Debits', totals.debit], ['Total Credits', totals.credit], ['Journal', loading ? 'Loading...' : 'Live'], ['Trial Balance', loading ? 'Loading...' : 'Live']].map(([label, value]) => (
          <div key={label} className="p-4 bg-white border rounded-lg shadow-sm">
            <p className="text-xs text-gray-500 uppercase">{label}</p>
            <p className="text-lg font-bold">{value}</p>
          </div>
        ))}
      </div>
    </div>
  )
}