import { createInertiaApp, type ResolvedComponent } from '@inertiajs/react'
import { createRoot } from 'react-dom/client'
import Layout from './components/Layout'
import './index.css'

createInertiaApp({
  resolve: (name: string) => {
    const pages = import.meta.glob<{ default: ResolvedComponent }>('./pages/**/*.tsx', { eager: true })
    const Page = pages[`./pages/${name}.tsx`]?.default
    if (!Page) {
      throw new Error(`Unknown Inertia page: ${name}`)
    }

    return (props: Record<string, unknown>) => (
      <Layout>
        <Page {...props} />
      </Layout>
    )
  },
  setup({ el, App, props }) {
    if (!el) return
    createRoot(el).render(<App {...props} />)
  },
})