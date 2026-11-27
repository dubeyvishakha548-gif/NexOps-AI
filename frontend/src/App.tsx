import { useEffect, useState } from 'react'
import Dashboard from './Dashboard'
import Login from './Login'
import { getDashboardSummary, getServices, getIncidents, getMonitoringHistory } from './api/client'

export interface DashboardData {
  summary: {
    services: { total: number; healthy: number; unhealthy: number; unknown: number }
    monitoring_metrics: {
      total_checks: number
      healthy_checks: number
      unhealthy_checks: number
      overall_uptime_percentage: number | null
      average_response_time_ms: number | null
    }
    service_metrics: Array<{
      service_id: number
      service_name: string
      uptime_percentage: number | null
      average_response_time_ms: number | null
    }>
    incidents: { open: number; critical: number; high: number; medium: number; low: number }
  }
  services: Awaited<ReturnType<typeof getServices>>['services']
  incidents: Awaited<ReturnType<typeof getIncidents>>['incidents']
  monitoringHistory: Awaited<ReturnType<typeof getMonitoringHistory>> | null
}

function App() {
  const [authenticated, setAuthenticated] = useState(
    Boolean(sessionStorage.getItem('nexops_token'))
  )
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [data, setData] = useState<DashboardData | null>(null)

  useEffect(() => {
    if (!authenticated) return

    let active = true

    async function loadBackendData() {
      setLoading(true)
      setError('')

      try {
        const [summary, services, incidents] = await Promise.all([
          getDashboardSummary(),
          getServices(),
          getIncidents(),
        ])

        const monitoringHistory = services.services.length > 0
          ? await getMonitoringHistory(services.services[0].id)
          : null

        if (active) {
          setData({ summary, services: services.services, incidents: incidents.incidents, monitoringHistory })
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : 'Backend connection failed')
          if (err instanceof Error && err.message.includes('login')) {
            sessionStorage.removeItem('nexops_token')
            setAuthenticated(false)
          }
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    loadBackendData()
    return () => { active = false }
  }, [authenticated])

  if (!authenticated) {
    return <Login onSuccess={() => setAuthenticated(true)} />
  }

  if (loading && !data) {
    return <div className="connection-notice">Connecting to NexOps backend...</div>
  }

  if (error && !data) {
    return (
      <div className="connection-error">
        {error}
        <button onClick={() => window.location.reload()}>Retry</button>
      </div>
    )
  }

  return data ? <Dashboard data={data} /> : <div className="connection-notice">Loading dashboard...</div>
}

export default App
