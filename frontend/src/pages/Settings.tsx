import { useForm, usePage } from '@inertiajs/react'

interface Org { id: number; name: string; base_currency: string; timezone: string; tax_number: string }

export default function Settings() {
  const { org } = usePage<{ org: Org }>().props
  const { data, setData, post, processing } = useForm({
    name: org.name, base_currency: org.base_currency, timezone: org.timezone, tax_number: org.tax_number,
  })
  return (
    <div className="p-6 max-w-2xl">
      <h1 className="text-2xl font-bold mb-4">Settings</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/orgs/settings/') }} className="grid grid-cols-2 gap-4">
        <input className="border p-2" placeholder="Name" value={data.name} onChange={(e) => setData('name', e.target.value)} />
        <input className="border p-2" placeholder="Base currency" value={data.base_currency} onChange={(e) => setData('base_currency', e.target.value)} />
        <input className="border p-2" placeholder="Timezone" value={data.timezone} onChange={(e) => setData('timezone', e.target.value)} />
        <input className="border p-2" placeholder="Tax number" value={data.tax_number} onChange={(e) => setData('tax_number', e.target.value)} />
        <button className="bg-blue-600 text-white px-4 py-2 rounded col-span-2" disabled={processing}>Save</button>
      </form>
    </div>
  )
}