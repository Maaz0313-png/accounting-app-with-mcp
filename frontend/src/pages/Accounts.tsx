import { useEffect, useState } from 'react'

interface Account {
  id: number
  code: string
  name: string
  type: string
}

export default function Accounts() {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/accounts/', { credentials: 'same-origin' })
      .then(async (response) => {
        if (!response.ok) throw new Error(`Unable to load accounts (${response.status})`)
        return response.json()
      })
      .then((data) => setAccounts(data.accounts ?? []))
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div>
      <h1 className="text-2xl font-bold">Chart of Accounts</h1>
      <p className="text-gray-600">Asset, liability, equity, income, expense accounts.</p>
      {loading && <p className="mt-4 text-gray-500">Loading accounts...</p>}
      {error && <p className="mt-4 text-red-600">{error}</p>}
      {!loading && !error && <table className="mt-4 w-full border-collapse border border-gray-200">
        <thead>
          <tr className="bg-gray-100">
            <th className="p-2 border text-left">Code</th>
            <th className="p-2 border text-left">Name</th>
            <th className="p-2 border text-left">Type</th>
          </tr>
        </thead>
        <tbody>
          {accounts.map((account) => (
            <tr key={account.id}>
              <td className="p-2 border">{account.code}</td>
              <td className="p-2 border">{account.name}</td>
              <td className="p-2 border">{account.type}</td>
            </tr>
          ))}
          {accounts.length === 0 && (
            <tr><td className="p-4 border text-gray-500" colSpan={3}>No accounts found.</td></tr>
          )}
        </tbody>
      </table>}
    </div>
  )
}