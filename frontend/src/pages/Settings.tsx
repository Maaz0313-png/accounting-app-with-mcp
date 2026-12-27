export default function Settings({ org }: { org?: string }) {
  return (
    <div>
      <h1 className="text-2xl font-bold">Settings</h1>
      <p className="text-gray-600">{org ? `Organization: ${org}` : 'No organization'}</p>
    </div>
  )
}