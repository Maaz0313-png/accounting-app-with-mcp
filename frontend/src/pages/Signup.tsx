export default function Signup() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold">Sign up</h1>
      <form className="mt-4 max-w-sm space-y-3">
        <label className="block text-sm">Email</label>
        <input type="email" name="email" className="w-full border p-2 rounded" required />
        <label className="block text-sm">Password</label>
        <input type="password" name="password" className="w-full border p-2 rounded" required minLength="12" />
        <button type="submit" className="bg-indigo-600 text-white px-4 py-2 rounded">Create account</button>
      </form>
    </div>
  )
}