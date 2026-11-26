import { createBrowserRouter } from 'react-router-dom'
import { AppShell } from '../components/layout/AppShell'
import { LandingPage } from '../pages/LandingPage'
import { DesignSystemPage } from '../pages/DesignSystemPage'
import { DashboardPage } from '../pages/DashboardPage'
import { SurfaceWaterPage } from '../pages/SurfaceWaterPage'
import { GroundwaterPage } from '../pages/GroundwaterPage'
import { IntelligencePage } from '../pages/IntelligencePage'
import { AuthPage } from '../pages/AuthPage'
import { ReportsPage } from '../pages/ReportsPage'
import { AdminPage } from '../pages/AdminPage'
import { RainfallPage } from '../pages/RainfallPage'

export const router = createBrowserRouter([{ element: <AppShell />, children: [
  { path: '/', element: <LandingPage /> },
  { path: '/dashboard', element: <DashboardPage /> },
  { path: '/surface-water', element: <SurfaceWaterPage /> },
  { path: '/rainfall', element: <RainfallPage /> },
  { path: '/groundwater', element: <GroundwaterPage /> },
  { path: '/intelligence', element: <IntelligencePage /> },
  { path: '/reports', element: <ReportsPage /> },
  { path: '/admin', element: <AdminPage /> },
  { path: '/auth', element: <AuthPage /> },
  { path: '/auth/login', element: <AuthPage /> },
  { path: '/auth/register', element: <AuthPage /> },
  { path: '/design-system', element: <DesignSystemPage /> },
] }])
