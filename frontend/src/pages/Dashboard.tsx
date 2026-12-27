export default function Dashboard({ org }: { org?: string }) {
  return (
    <div>
      <h1 className="text-2xl font-bold">Dashboard</h1>
      <p className="text-gray-600">{org ? `Organization: ${org}` : 'No organization selected'}</p>
      <div className="mt-4 grid grid-cols-2 md:cols-4 gap-4">
        {[['Cash', '₨ 0'], ['Receivables', '₨ 0'], ['Payables', '₨ 0'], ['Net Income', '₨ 0']].map(([label, value]) => (
          <div key={label} className="p-4 bg-white border rounded-lg shadow-sm">
            <p className="text-xs text-gray-500 uppercase">{label}</p>
            <p className="text-lg font-bold">{value}</p>
          </div>
        ))}
      </div>
    </div>
  )
}