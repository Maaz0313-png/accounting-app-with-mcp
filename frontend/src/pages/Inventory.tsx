import { useForm, usePage } from '@inertiajs/react'

interface Product { id: number; sku: string; name: string; unit: string; cost_method: string; reorder_point: string }

export default function Inventory() {
  const { products } = usePage<{ products: Product[] }>().props
  const { data, setData, post, processing } = useForm({ sku: '', name: '', unit: 'pcs', cost_method: 'avg', reorder_point: '' })
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Inventory</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/app/inventory/create/') }} className="mb-6 grid grid-cols-6 gap-2">
        <input className="border p-2" placeholder="SKU" value={data.sku} onChange={(e) => setData('sku', e.target.value)} />
        <input className="border p-2" placeholder="Name" value={data.name} onChange={(e) => setData('name', e.target.value)} />
        <input className="border p-2" placeholder="Unit" value={data.unit} onChange={(e) => setData('unit', e.target.value)} />
        <select className="border p-2" value={data.cost_method} onChange={(e) => setData('cost_method', e.target.value)}>
          <option value="avg">Average</option>
          <option value="fifo">FIFO</option>
        </select>
        <input className="border p-2" placeholder="Reorder" value={data.reorder_point} onChange={(e) => setData('reorder_point', e.target.value)} />
        <button className="bg-blue-600 text-white px-4 py-2 rounded" disabled={processing}>Add</button>
      </form>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">SKU</th><th className="p-2 text-left">Name</th><th className="p-2 text-left">Unit</th><th className="p-2 text-left">Method</th><th className="p-2 text-left">Reorder</th></tr></thead>
        <tbody>
          {products.map((p) => (
            <tr key={p.id} className="border-t">
              <td className="p-2">{p.sku}</td>
              <td className="p-2">{p.name}</td>
              <td className="p-2">{p.unit}</td>
              <td className="p-2">{p.cost_method}</td>
              <td className="p-2">{p.reorder_point}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}