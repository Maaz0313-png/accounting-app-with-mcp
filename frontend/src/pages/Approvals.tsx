export default function Approvals({ items = [] }: { items?: Array<{id: number; action: string; status: string; created_at: string}> }) {
  return (
    <div>
      <h1 className="text-2xl font-bold">Approvals</h1>
      <p className="text-gray-600">Pending risky agent actions awaiting human approval.</p>
      {items.length === 0 ? <p className="mt-4 text-gray-500">No pending approvals.</p> : <table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Action</th><th className="p-2 border text-left">Status</th><th className="p-2 border text-left">Created</th></tr></thead><tbody>{items.map((item) => <tr key={item.id}><td className="p-2 border">{item.action}</td><td className="p-2 border">{item.status}</td><td className="p-2 border">{item.created_at}</td></tr>)}</tbody></table>}
    </div>
  )
}