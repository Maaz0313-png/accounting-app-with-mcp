import { useForm, usePage } from '@inertiajs/react'

interface Account {
  id: number
  code: string
  name: string
  type: string
  parent_id: number | null
  is_active: boolean
}

export default function Accounts() {
  const { accounts, types } = usePage<{ accounts: Account[]; types: string[] }>().props
  const { data, setData, post, processing, errors } = useForm({
    code: '', name: '', type: 'asset', parent_id: '',
  })

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Chart of Accounts</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/app/accounts/create/') }} className="mb-6 grid grid-cols-4 gap-2">
        <input className="border p-2" placeholder="Code" value={data.code} onChange={(e) => setData('code', e.target.value)} />
        <input className="border p-2" placeholder="Name" value={data.name} onChange={(e) => setData('name', e.target.value)} />
        <select className="border p-2" value={data.type} onChange={(e) => setData('type', e.target.value)}>
          {types.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <button className="bg-blue-600 text-white px-4 py-2 rounded" disabled={processing}>Add</button>
      </form>
      {errors.code && <p className="text-red-600">{errors.code}</p>}
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Code</th><th className="p-2 text-left">Name</th><th className="p-2 text-left">Type</th></tr></thead>
        <tbody>
          {accounts.map((a) => (
            <tr key={a.id} className="border-t">
              <td className="p-2">{a.code}</td>
              <td className="p-2">{a.name}</td>
              <td className="p-2">{a.type}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}