export default function ConnectedAgents({ grants = [] }: { grants?: Array<{id: number; scope: string; expires: string}> }) {
  return (
    <div>
      <h1 className="text-2xl font-bold">Connected Agents</h1>
      <p className="text-gray-600">View and revoke OAuth grants for AI agents.</p>
      {grants.length === 0 ? <p className="mt-4 text-gray-500">No OAuth grants yet.</p> : <table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Grant</th><th className="p-2 border text-left">Scopes</th><th className="p-2 border text-left">Expires</th></tr></thead><tbody>{grants.map((grant) => <tr key={grant.id}><td className="p-2 border">{grant.id}</td><td className="p-2 border">{grant.scope}</td><td className="p-2 border">{grant.expires}</td></tr>)}</tbody></table>}
    </div>
  )
}