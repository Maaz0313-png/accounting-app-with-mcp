import { usePage } from '@inertiajs/react'

interface Log { id: number; action: string; source: string; created_at: string }

export default function AuditLog() {
  const { logs } = usePage<{ logs: Log[] }>().props
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Audit Log</h1>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Action</th><th className="p-2 text-left">Source</th><th className="p-2 text-left">Created</th></tr></thead>
        <tbody>
          {logs.map((l) => (
            <tr key={l.id} className="border-t"><td className="p-2">{l.action}</td><td className="p-2">{l.source}</td><td className="p-2">{l.created_at}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}