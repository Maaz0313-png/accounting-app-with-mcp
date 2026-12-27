export default function MfaVerify({ csrfToken }: { csrfToken: string }) {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold">MFA verification</h1>
      <form action="/mfa/" method="POST" className="mt-4 max-w-sm space-y-3">
        <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
        <label className="block text-sm">6-digit code</label>
        <input type="text" name="code" className="w-full border p-2 rounded" required maxLength={6} />
        <button type="submit" className="bg-indigo-600 text-white px-4 py-2 rounded">Verify</button>
      </form>
    </div>
  )
}