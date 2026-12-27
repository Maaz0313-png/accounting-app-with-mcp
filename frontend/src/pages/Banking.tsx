import { useEffect, useState } from 'react'

interface BankAccount { id: number; name: string; bank_name: string; account_number: string; currency: string; opening_balance: string }

export default function Banking() {
  const [rows, setRows] = useState<BankAccount[]>([])
  useEffect(() => {
    fetch('/api/bank-accounts/', { credentials: 'same-origin' }).then((response) => response.json()).then((data) => setRows(data.bank_accounts ?? []))
  }, [])
  return <div><h1 className="text-2xl font-bold">Banking</h1><p className="text-gray-600">Cash and bank accounts.</p><table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Name</th><th className="p-2 border text-left">Bank</th><th className="p-2 border text-left">Account</th><th className="p-2 border text-left">Currency</th><th className="p-2 border text-left">Opening Balance</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td className="p-2 border">{row.name}</td><td className="p-2 border">{row.bank_name}</td><td className="p-2 border">{row.account_number}</td><td className="p-2 border">{row.currency}</td><td className="p-2 border">{row.opening_balance}</td></tr>)}</tbody></table></div>
}