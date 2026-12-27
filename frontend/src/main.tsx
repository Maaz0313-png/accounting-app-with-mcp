import { createInertiaApp } from '@inertiajs/react'
import { createRoot } from 'react-dom/client'
import Layout from './components/Layout'

createInertiaApp({
  resolve: (name: string) => {
    const pages = import.meta.glob('./pages/**/*.tsx', { eager: true })
    const Page = pages[`./pages/${name}.tsx`] as React.ComponentType
    return (props: any) => (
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