import { useForm, usePage } from '@inertiajs/react'

interface Entry { id: number; number: string; date: string; narration: string; status: string }

export default function Journals() {
  const { entries } = usePage<{ entries: Entry[] }>().props
  const { data, setData, post, processing } = useForm({ number: '', date: '', narration: '' })
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Journals</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/app/journals/create/') }} className="mb-6 grid grid-cols-4 gap-2">
        <input className="border p-2" placeholder="Number" value={data.number} onChange={(e) => setData('number', e.target.value)} />
        <input className="border p-2" type="date" value={data.date} onChange={(e) => setData('date', e.target.value)} />
        <input className="border p-2" placeholder="Narration" value={data.narration} onChange={(e) => setData('narration', e.target.value)} />
        <button className="bg-blue-600 text-white px-4 py-2 rounded" disabled={processing}>Add Draft</button>
      </form>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Number</th><th className="p-2 text-left">Date</th><th className="p-2 text-left">Status</th><th className="p-2 text-left">Narration</th></tr></thead>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id} className="border-t">
              <td className="p-2">{e.number}</td>
              <td className="p-2">{e.date}</td>
              <td className="p-2">{e.status}</td>
              <td className="p-2">{e.narration}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}