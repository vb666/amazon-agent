import { lazy, Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import MainLayout from './layouts/MainLayout'
import PageLoading from './components/PageLoading'
import ErrorBoundary from './components/ErrorBoundary'

const Login = lazy(() => import('./pages/Login'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Products = lazy(() => import('./pages/Products'))
const CompetitorAnalysis = lazy(() => import('./pages/CompetitorAnalysis'))
const Titles = lazy(() => import('./pages/Titles'))
const Images = lazy(() => import('./pages/Images'))
const Listings = lazy(() => import('./pages/Listings'))
const Monitors = lazy(() => import('./pages/Monitors'))
const Stores = lazy(() => import('./pages/Stores'))
const Settings = lazy(() => import('./pages/Settings'))
const Pipeline = lazy(() => import('./pages/Pipeline'))
const Users = lazy(() => import('./pages/Users'))

function App() {
  return (
    <ErrorBoundary>
      <Suspense fallback={<PageLoading />}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<MainLayout />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="pipeline" element={<Pipeline />} />
            <Route path="products" element={<Products />} />
            <Route path="competitor-analysis" element={<CompetitorAnalysis />} />
            <Route path="titles" element={<Titles />} />
            <Route path="images" element={<Images />} />
            <Route path="listings" element={<Listings />} />
            <Route path="monitors" element={<Monitors />} />
            <Route path="stores" element={<Stores />} />
            <Route path="users" element={<Users />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </Suspense>
    </ErrorBoundary>
  )
}

export default App
