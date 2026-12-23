import { usePage } from '@inertiajs/react'

interface Item { id: number; action: string; status: string; created_at: string }

export default function Approvals() {
  const { items } = usePage<{ items: Item[] }>().props
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Approvals</h1>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Action</th><th className="p-2 text-left">Status</th><th className="p-2 text-left">Created</th></tr></thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.id} className="border-t"><td className="p-2">{i.action}</td><td className="p-2">{i.status}</td><td className="p-2">{i.created_at}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}