import { router } from '@inertiajs/react'

type Item = { id: number; action: string; status: string; created_at: string; payload: Record<string, unknown>; result: Record<string, unknown>; idempotency_key: string; mcp_client: string; requested_by__email: string | null; reviewed_by__email: string | null }

export default function Approvals({ items = [] }: { items?: Item[] }) {
  const decide = (id: number, decision: 'approved' | 'rejected' | 'cancelled') => {
    if (window.confirm(`${decision[0].toUpperCase()}${decision.slice(1)} approval ${id}?`)) {
      router.post(`/approvals/${id}/${decision}/`)
    }
  }
  return (
    <div>
      <h1 className="text-2xl font-bold">Approvals</h1>
      <p className="text-gray-600">Review proposed accounting actions. Approval executes the stored proposal once.</p>
      {items.length === 0 && <p className="mt-4 text-gray-500">No approval requests.</p>}
      <div className="mt-4 grid gap-4">
        {items.map((item) => <article key={item.id} className="rounded border bg-white p-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div><h2 className="font-semibold">{item.action} <span className="text-gray-500">#{item.id}</span></h2><p className="text-sm text-gray-600">{item.status} · requested by {item.requested_by__email || 'unknown'} · {item.created_at}</p></div>
            {item.status === 'pending' && <div className="flex gap-2"><button className="rounded bg-indigo-600 px-3 py-2 text-white" onClick={() => decide(item.id, 'approved')}>Approve</button><button className="rounded border px-3 py-2" onClick={() => decide(item.id, 'rejected')}>Reject</button><button className="rounded border px-3 py-2" onClick={() => decide(item.id, 'cancelled')}>Cancel</button></div>}
          </div>
          <pre className="mt-3 overflow-auto rounded bg-gray-50 p-3 text-xs">{JSON.stringify(item.payload, null, 2)}</pre>
          {Object.keys(item.result || {}).length > 0 && <p className="mt-2 text-sm">Result: {JSON.stringify(item.result)}</p>}
          <p className="mt-2 text-xs text-gray-500">Client: {item.mcp_client || 'web'} {item.idempotency_key ? `· key ${item.idempotency_key}` : ''}{item.reviewed_by__email ? ` · reviewed by ${item.reviewed_by__email}` : ''}</p>
        </article>)}
      </div>
    </div>
  )
}
