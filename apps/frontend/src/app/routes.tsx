import type { RouteObject } from 'react-router'

import { AppLayout } from '@/components/app-layout'
import { AmrPage } from '@/pages/amr-page'
import { ChangeoverPage } from '@/pages/changeover-page'
import { DashboardPage } from '@/pages/dashboard-page'
import { ErrorPage } from '@/pages/error-page'
import { LayoutPage } from '@/pages/layout-page'
import { NotFoundPage } from '@/pages/not-found-page'
import { PlaceholderPage } from '@/pages/placeholder-page'
import { SimulationPage } from '@/pages/simulation-page'

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <AppLayout />,
    errorElement: <ErrorPage />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: 'layout', element: <LayoutPage /> },
      { path: 'simulation', element: <SimulationPage /> },
      { path: 'changeover', element: <ChangeoverPage /> },
      { path: 'amr', element: <AmrPage /> },
      { path: 'copilot', element: <PlaceholderPage page="copilot" /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
