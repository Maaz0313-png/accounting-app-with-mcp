import { useForm, usePage } from '@inertiajs/react'

interface BankAccount { id: number; name: string; account_number: string; bank_name: string; currency: string; opening_balance: string }
interface Gl { id: number; code: string; name: string }

export default function Banking() {
  const { bank_accounts, gl_accounts } = usePage<{ bank_accounts: BankAccount[]; gl_accounts: Gl[] }>().props
  const { data, setData, post, processing } = useForm({ name: '', account_number: '', bank_name: '', currency: 'PKR', opening_balance: '', gl_account_id: '' })
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Banking</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/app/banking/create/') }} className="mb-6 grid grid-cols-7 gap-2">
        <input className="border p-2" placeholder="Name" value={data.name} onChange={(e) => setData('name', e.target.value)} />
        <input className="border p-2" placeholder="Account #" value={data.account_number} onChange={(e) => setData('account_number', e.target.value)} />
        <input className="border p-2" placeholder="Bank" value={data.bank_name} onChange={(e) => setData('bank_name', e.target.value)} />
        <input className="border p-2" placeholder="Currency" value={data.currency} onChange={(e) => setData('currency', e.target.value)} />
        <input className="border p-2" placeholder="Opening" value={data.opening_balance} onChange={(e) => setData('opening_balance', e.target.value)} />
        <select className="border p-2" value={data.gl_account_id} onChange={(e) => setData('gl_account_id', e.target.value)}>
          <option value="">GL Account</option>
          {gl_accounts.map((g) => <option key={g.id} value={g.id}>{g.code} {g.name}</option>)}
        </select>
        <button className="bg-blue-600 text-white px-4 py-2 rounded" disabled={processing}>Add</button>
      </form>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Name</th><th className="p-2 text-left">Account #</th><th className="p-2 text-left">Bank</th><th className="p-2 text-left">Currency</th><th className="p-2 text-left">Opening</th></tr></thead>
        <tbody>
          {bank_accounts.map((b) => (
            <tr key={b.id} className="border-t">
              <td className="p-2">{b.name}</td>
              <td className="p-2">{b.account_number}</td>
              <td className="p-2">{b.bank_name}</td>
              <td className="p-2">{b.currency}</td>
              <td className="p-2">{b.opening_balance}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}