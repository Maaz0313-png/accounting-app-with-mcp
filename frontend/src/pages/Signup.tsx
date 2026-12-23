import { useForm } from '@inertiajs/react'

export default function Signup() {
  const { data, setData, post, processing, errors } = useForm({ email: '', password: '' })
  return (
    <div className="p-6 max-w-md mx-auto">
      <h1 className="text-2xl font-bold mb-4">Sign up</h1>
      <form onSubmit={(e) => { e.preventDefault(); post('/signup/') }} className="space-y-3">
        <input className="border p-2 w-full" placeholder="Email" value={data.email} onChange={(e) => setData('email', e.target.value)} />
        {errors.email && <p className="text-red-600 text-sm">{errors.email}</p>}
        <input className="border p-2 w-full" type="password" placeholder="Password" value={data.password} onChange={(e) => setData('password', e.target.value)} />
        {errors.password && <p className="text-red-600 text-sm">{errors.password}</p>}
        <button className="bg-blue-600 text-white px-4 py-2 rounded w-full" disabled={processing}>Sign up</button>
      </form>
    </div>
  )
}