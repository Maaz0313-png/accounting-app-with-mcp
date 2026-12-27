export default function CreateOrg() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold">Create organization</h1>
      <form className="mt-4 max-w-sm space-y-3">
        <label className="block text-sm">Name</label>
        <input name="name" className="w-full border p-2 rounded" required />
        <label className="block text-sm">Slug</label>
        <input name="slug" className="w-full border p-2 rounded" required />
        <button type="submit" className="bg-indigo-600 text-white px-4 py-2 rounded">Create</button>
      </form>
    </div>
  )
}