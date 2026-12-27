import { useEffect, useState } from 'react'

interface Product { id: number; sku: string; name: string; unit: string; cost_method: string; reorder_point: string }

export default function Inventory() {
  const [rows, setRows] = useState<Product[]>([])
  useEffect(() => {
    fetch('/api/products/', { credentials: 'same-origin' }).then((response) => response.json()).then((data) => setRows(data.products ?? []))
  }, [])
  return <div><h1 className="text-2xl font-bold">Inventory</h1><p className="text-gray-600">Products and inventory configuration.</p><table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">SKU</th><th className="p-2 border text-left">Name</th><th className="p-2 border text-left">Unit</th><th className="p-2 border text-left">Cost Method</th><th className="p-2 border text-left">Reorder Point</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td className="p-2 border">{row.sku}</td><td className="p-2 border">{row.name}</td><td className="p-2 border">{row.unit}</td><td className="p-2 border">{row.cost_method}</td><td className="p-2 border">{row.reorder_point}</td></tr>)}</tbody></table></div>
}