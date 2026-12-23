import { useForm, usePage } from '@inertiajs/react'

interface Invoice { id: number; number: string; date: string; status: string; total: string }
interface Party { id: number; name: string }

export default function Sales() {
  const { invoices, parties } = usePage<{ invoices: Invoice[]; parties: Party[] }>().props
  const { data, setData, post, processing } = useForm({ number: '', date: '', total: '', party_id: '' })
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Sales</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/app/sales/create/') }} className="mb-6 grid grid-cols-5 gap-2">
        <input className="border p-2" placeholder="Number" value={data.number} onChange={(e) => setData('number', e.target.value)} />
        <input className="border p-2" type="date" value={data.date} onChange={(e) => setData('date', e.target.value)} />
        <select className="border p-2" value={data.party_id} onChange={(e) => setData('party_id', e.target.value)}>
          <option value="">Customer</option>
          {parties.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <input className="border p-2" placeholder="Total" value={data.total} onChange={(e) => setData('total', e.target.value)} />
        <button className="bg-blue-600 text-white px-4 py-2 rounded" disabled={processing}>Add Invoice</button>
      </form>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Number</th><th className="p-2 text-left">Date</th><th className="p-2 text-left">Status</th><th className="p-2 text-left">Total</th></tr></thead>
        <tbody>
          {invoices.map((i) => (
            <tr key={i.id} className="border-t">
              <td className="p-2">{i.number}</td>
              <td className="p-2">{i.date}</td>
              <td className="p-2">{i.status}</td>
              <td className="p-2">{i.total}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}