import { usePage } from '@inertiajs/react'

interface TB { code: string; name: string; debit: string; credit: string; balance: string }
interface PL { income: string; expense: string; net: string }
interface BS { assets: string; liabilities: string; equity: string }

export default function Reports() {
  const { trial_balance, pl, bs } = usePage<{ trial_balance: TB[]; pl: PL; bs: BS }>().props
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Reports</h1>
      <h2 className="text-lg font-semibold mt-4">Trial Balance</h2>
      <table className="w-full border mb-4">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Code</th><th className="p-2 text-left">Name</th><th className="p-2 text-left">Debit</th><th className="p-2 text-left">Credit</th><th className="p-2 text-left">Balance</th></tr></thead>
        <tbody>
          {trial_balance.map((r, i) => (
            <tr key={i} className="border-t"><td className="p-2">{r.code}</td><td className="p-2">{r.name}</td><td className="p-2">{r.debit}</td><td className="p-2">{r.credit}</td><td className="p-2">{r.balance}</td></tr>
          ))}
        </tbody>
      </table>
      <h2 className="text-lg font-semibold">Profit & Loss</h2>
      <p>Income: {pl.income} | Expense: {pl.expense} | Net: {pl.net}</p>
      <h2 className="text-lg font-semibold mt-4">Balance Sheet</h2>
      <p>Assets: {bs.assets} | Liabilities: {bs.liabilities} | Equity: {bs.equity}</p>
    </div>
  )
}