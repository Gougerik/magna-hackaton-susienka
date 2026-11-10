import type { RouteObject } from 'react-router'

import { AppLayout } from '@/components/app-layout'
import { CopilotPage } from '@/pages/copilot-page'
import { DashboardPage } from '@/pages/dashboard-page'
import { ErrorPage } from '@/pages/error-page'
import { LayoutPage } from '@/pages/layout-page'
import { NotFoundPage } from '@/pages/not-found-page'
import { PlaceholderPage } from '@/pages/placeholder-page'

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <AppLayout />,
    errorElement: <ErrorPage />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: 'layout', element: <LayoutPage /> },
      { path: 'simulation', element: <PlaceholderPage page="simulation" /> },
      { path: 'changeover', element: <PlaceholderPage page="changeover" /> },
      { path: 'amr', element: <PlaceholderPage page="amr" /> },
      { path: 'copilot', element: <CopilotPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
