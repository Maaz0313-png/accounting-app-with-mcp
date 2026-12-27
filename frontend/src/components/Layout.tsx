import { Link, usePage } from '@inertiajs/react'
import { useState } from 'react'

const NAV = [
  { name: 'Dashboard', href: '/' },
  { name: 'Accounts', href: '/accounts/' },
  { name: 'Journals', href: '/journals/' },
  { name: 'Sales', href: '/sales/' },
  { name: 'Purchases', href: '/purchases/' },
  { name: 'Banking', href: '/banking/' },
  { name: 'Inventory', href: '/inventory/' },
  { name: 'Reports', href: '/reports/' },
  { name: 'Settings', href: '/settings/' },
  { name: 'Approvals', href: '/approvals/' },
  { name: 'Connected Agents', href: '/connected-agents/' },
  { name: 'Audit Log', href: '/audit-log/' },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const page = usePage() as unknown as { props: { org?: string; user?: string } }
  const [open, setOpen] = useState(false)

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex justify-between h-16 items-center">
            <div className="flex items-center gap-2">
              <span className="font-bold text-indigo-600 text-lg">LedgerMCP</span>
              {page.props.org && <span className="ml-2 text-sm text-gray-500">{page.props.org}</span>}
            </div>
            <div className="hidden md:flex items-center gap-6">
              {NAV.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="text-sm font-medium text-gray-600 hover:text-indigo-600 hover:border-b hover:border-indigo-600 pb-1"
                  as="a"
                >
                  {item.name}
                </Link>
              ))}
            </div>
            <div className="ml-auto">
              <button className="text-sm text-gray-600 hover:text-gray-900" onClick={() => setOpen(!open)}>
                Menu
              </button>
            </div>
          </div>
        </div>
        {open && (
          <div className="md:hidden border-t border-gray-200 bg-white p-4">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="block px-4 py-2 text-sm text-gray-600 hover:bg-gray-50 hover:text-indigo-600"
                as="a"
              >
                {item.name}
              </Link>
            ))}
          </div>
        )}
      </nav>
      <main className="max-w-7xl mx-auto px-4 py-6">{children}</main>
    </div>
  )
}