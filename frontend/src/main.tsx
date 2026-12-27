import { createInertiaApp } from '@inertiajs/react'
import { createRoot } from 'react-dom/client'

createInertiaApp({
  resolve: (name: string) => {
    const pages = import.meta.glob('./pages/**/*.tsx', { eager: true })
    return pages[`./pages/${name}.tsx`] as React.ComponentType
  },
  setup({ el, App, props }) {
    if (!el) return
    createRoot(el).render(<App {...props} />)
  },
})