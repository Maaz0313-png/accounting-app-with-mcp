export default function Login({ csrfToken }: { csrfToken: string }) {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold">Log in</h1>
      <form action="/login/" method="POST" className="mt-4 max-w-sm space-y-3">
        <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
        <label className="block text-sm">Email</label>
        <input type="email" name="email" className="w-full border p-2 rounded" required />
        <label className="block text-sm">Password</label>
        <input type="password" name="password" className="w-full border p-2 rounded" required />
        <button type="submit" className="bg-indigo-600 text-white px-4 py-2 rounded">Log in</button>
      </form>
    </div>
  )
}