export default function AuditLog({ logs = [] }: { logs?: Array<{id: number; action: string; source: string; created_at: string}> }) {
  return (
    <div>
      <h1 className="text-2xl font-bold">Audit Log</h1>
      <p className="text-gray-600">Append-only log of all web and MCP actions.</p>
      {logs.length === 0 ? <p className="mt-4 text-gray-500">No audit entries.</p> : <table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Action</th><th className="p-2 border text-left">Source</th><th className="p-2 border text-left">Created</th></tr></thead><tbody>{logs.map((log) => <tr key={log.id}><td className="p-2 border">{log.action}</td><td className="p-2 border">{log.source}</td><td className="p-2 border">{log.created_at}</td></tr>)}</tbody></table>}
    </div>
  )
}