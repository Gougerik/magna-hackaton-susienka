import { MaterialsPage } from '@/pages/materials-page'

const APP_TITLE = 'Intelligent logistic supermarket'

export const App = () => (
  <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-6 p-8">
    <h1 className="text-2xl font-semibold">{APP_TITLE}</h1>
    <MaterialsPage />
  </main>
)

export default App
