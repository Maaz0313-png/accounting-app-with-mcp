import { useEffect, useState } from 'react'

interface Invoice { id: number; number: string; party__name: string; date: string; status: string; total: string }

export default function Sales() {
  const [rows, setRows] = useState<Invoice[]>([])
  useEffect(() => {
    fetch('/api/invoices/', { credentials: 'same-origin' }).then((response) => response.json()).then((data) => setRows(data.invoices ?? []))
  }, [])
  return <div><h1 className="text-2xl font-bold">Sales</h1><p className="text-gray-600">Customers and invoices.</p><table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Invoice</th><th className="p-2 border text-left">Customer</th><th className="p-2 border text-left">Date</th><th className="p-2 border text-left">Status</th><th className="p-2 border text-left">Total</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td className="p-2 border">{row.number}</td><td className="p-2 border">{row.party__name}</td><td className="p-2 border">{row.date}</td><td className="p-2 border">{row.status}</td><td className="p-2 border">₨ {row.total}</td></tr>)}</tbody></table></div>
}