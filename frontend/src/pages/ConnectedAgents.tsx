import { usePage } from '@inertiajs/react'

interface Grant { id: number; token: string; scope: string; expires: string }

export default function ConnectedAgents() {
  const { grants } = usePage<{ grants: Grant[] }>().props
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Connected Agents</h1>
      <table className="w-full border">
        <thead><tr className="bg-gray-100"><th className="p-2 text-left">Scope</th><th className="p-2 text-left">Expires</th></tr></thead>
        <tbody>
          {grants.map((g) => (
            <tr key={g.id} className="border-t"><td className="p-2">{g.scope}</td><td className="p-2">{g.expires}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}