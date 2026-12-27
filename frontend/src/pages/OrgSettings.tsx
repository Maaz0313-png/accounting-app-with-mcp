export default function OrgSettings({ org }: { org?: { id?: number; name?: string; base_currency?: string; timezone?: string; tax_number?: string } }) {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold">Organization settings</h1>
      <p className="text-gray-600">{org?.name}</p>
      <form className="mt-4 max-w-sm space-y-3">
        <label className="block text-sm">Base currency</label>
        <input name="base_currency" defaultValue={org?.base_currency ?? "PKR"} className="w-full border p-2 rounded" />
        <label className="block text-sm">Timezone</label>
        <input name="timezone" defaultValue={org?.timezone ?? "Asia/Karachi"} className="w-full border p-2 rounded" />
        <label className="block text-sm">Tax number</label>
        <input name="tax_number" defaultValue={org?.tax_number ?? ""} className="w-full border p-2 rounded" />
        <button type="submit" className="bg-indigo-600 text-white px-4 py-2 rounded">Save</button>
      </form>
    </div>
  )
}