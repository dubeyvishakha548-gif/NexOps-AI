import { useEffect, useState } from 'react'
import './App.css'
import { analyzeIncident, getRemediations, getAuditLogs, approveRemediation, rejectRemediation, executeRemediation, type AIAnalysis, type Remediation, type AuditLog } from './api/client'
import type { DashboardData } from './App'

function Dashboard({ data }: { data: DashboardData }) {
  const [analysisByIncident, setAnalysisByIncident] = useState<Record<number, AIAnalysis>>({})
  const [analyzingIncidentId, setAnalyzingIncidentId] = useState<number | null>(null)
  const [analysisErrors, setAnalysisErrors] = useState<Record<number, string>>({})
  const [remediations, setRemediations] = useState<Remediation[]>([])
  const [remediationError, setRemediationError] = useState('')
  const [remediationLoading, setRemediationLoading] = useState(true)
  const [remediationBusyId, setRemediationBusyId] = useState<number | null>(null)
  const [executionMessage, setExecutionMessage] = useState('')
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([])
  const [auditLogError, setAuditLogError] = useState('')
  const [auditLogLoading, setAuditLogLoading] = useState(true)

  async function loadAuditLogs() {
    setAuditLogLoading(true)
    try {
      const result = await getAuditLogs()
      setAuditLogs(result.audit_logs)
      setAuditLogError('')
    } catch (error) {
      setAuditLogError(error instanceof Error ? error.message : 'Could not load audit logs')
    } finally {
      setAuditLogLoading(false)
    }
  }

  async function loadRemediations() {
    setRemediationLoading(true)
    try {
      const result = await getRemediations()
      setRemediations(result.remediations)
      setRemediationError('')
    } catch (error) {
      setRemediationError(error instanceof Error ? error.message : 'Could not load remediations')
    } finally {
      setRemediationLoading(false)
    }
  }

  useEffect(() => {
    void loadRemediations()
    void loadAuditLogs()
  }, [])

  async function handleRemediationReview(id: number, decision: 'approve' | 'reject') {
    setRemediationBusyId(id)
    setRemediationError('')
    setExecutionMessage('')
    try {
      if (decision === 'approve') {
        await approveRemediation(id)
      } else {
        await rejectRemediation(id)
      }
      await loadRemediations()
    } catch (error) {
      setRemediationError(error instanceof Error ? error.message : 'Review action failed')
    } finally {
      setRemediationBusyId(null)
    }
  }

  async function handleRemediationExecute(id: number) {
    setRemediationBusyId(id)
    setRemediationError('')
    setExecutionMessage('')
    try {
      const result = await executeRemediation(id)
      setExecutionMessage(result.warning)
      await loadRemediations()
    } catch (error) {
      setRemediationError(error instanceof Error ? error.message : 'Execution failed')
    } finally {
      setRemediationBusyId(null)
    }
  }

  async function handleAnalyze(incidentId: number) {
    setAnalyzingIncidentId(incidentId)
    setAnalysisErrors(previous => ({ ...previous, [incidentId]: '' }))

    try {
      const result = await analyzeIncident(incidentId)
      setAnalysisByIncident(previous => ({ ...previous, [incidentId]: result }))
    } catch (error) {
      setAnalysisErrors(previous => ({
        ...previous,
        [incidentId]: error instanceof Error ? error.message : 'AI analysis failed',
      }))
    } finally {
      setAnalyzingIncidentId(null)
    }
  }
  const { summary, services, incidents } = data
  const metrics = summary.monitoring_metrics
  const serviceStats = summary.services
  const incidentStats = summary.incidents

  const uptime = metrics.overall_uptime_percentage
  const responseTime = metrics.average_response_time_ms

  const formatTime = (value: string) => {
    const date = new Date(value)
    return Number.isNaN(date.getTime())
      ? 'Time unavailable'
      : date.toLocaleString()
  }

  const history = data.monitoringHistory?.history ?? []
  const chartRecords = [...history].reverse().slice(-24)
  const maxResponse = Math.max(...chartRecords.map(item => item.response_time_ms ?? 0), 1)
  const bars = chartRecords.map(item => ({
    height: item.response_time_ms === null ? 0 : Math.max((item.response_time_ms / maxResponse) * 100, 5),
    responseTime: item.response_time_ms,
  }))

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">N</div>
          <div>
            <h2>NexOps<span> AI</span></h2>
            <small>INTELLIGENT OPERATIONS</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav>
          <a className="nav-item active" href="#overview"><span>?</span> Overview</a>
          <a className="nav-item" href="#services"><span>?</span> Services</a>
          <a className="nav-item" href="#incidents"><span>!</span> Incidents <b>{incidentStats.open}</b></a>
          <a className="nav-item" href="#incidents"><span>?</span> AI Analysis</a>
          <a className="nav-item" href="#remediations"><span>?</span> Remediations</a>
          <a className="nav-item" href="#monitoring-history"><span>?</span> Monitoring History</a>
        </nav>

        <div className="nav-label system-label">SYSTEM</div>
        <nav>
          <a className="nav-item" href="#audit-logs"><span>?</span> Audit Logs</a>
          <a className="nav-item" href="#"><span>?</span> Settings</a>
        </nav>

        <div className="sidebar-bottom">
          <div className="online-dot"></div>
          <div><strong>Backend connected</strong><small>Live database status</small></div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> Overview</div>
          <div className="topbar-right">
            <div className="live-indicator"><i></i> LIVE MONITORING</div>
            <div className="avatar">VD</div>
            <div className="user-info"><strong>Administrator</strong><small>System Admin</small></div>
          </div>
        </header>

        <section id="overview" className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">OPERATIONS CENTER</div>
              <h1>System Overview</h1>
              <p>Monitor infrastructure health and manage incidents in real time.</p>
            </div>
            <button className="refresh-button" onClick={() => window.location.reload()}>? Refresh</button>
          </div>

          <div className="demo-notice">
            CONNECTED TO BACKEND · Metrics below are retrieved from your database.
          </div>

          <div className="metrics-grid">
            <div className="metric-card">
              <div className="metric-top"><span>Total Services</span><span className="metric-icon blue">?</span></div>
              <div className="metric-value">{serviceStats.total.toString().padStart(2, '0')}</div>
              <div className="metric-foot"><span className="green-text">{serviceStats.healthy} Healthy</span><span>{serviceStats.unhealthy} Unhealthy</span></div>
            </div>

            <div className="metric-card">
              <div className="metric-top"><span>Overall Uptime</span><span className="metric-icon green">?</span></div>
              <div className="metric-value">{uptime === null ? '—' : uptime}<span className="unit">{uptime === null ? '' : '%'}</span></div>
              <div className="metric-foot"><span className="green-text">{metrics.healthy_checks} Healthy checks</span><span>Recorded checks</span></div>
            </div>

            <div className="metric-card">
              <div className="metric-top"><span>Avg Response Time</span><span className="metric-icon purple">?</span></div>
              <div className="metric-value">{responseTime === null ? '—' : responseTime}<span className="unit">{responseTime === null ? '' : ' ms'}</span></div>
              <div className="metric-foot"><span>{metrics.total_checks} Total checks</span><span>Across services</span></div>
            </div>

            <div className="metric-card">
              <div className="metric-top"><span>Open Incidents</span><span className="metric-icon orange">!</span></div>
              <div className="metric-value">{incidentStats.open.toString().padStart(2, '0')}</div>
              <div className="metric-foot"><span className="orange-text">{incidentStats.critical} Critical</span><span>Needs attention</span></div>
            </div>
          </div>

          <div className="content-grid">
            <section id="monitoring-history" className="panel chart-panel">
              <div className="panel-heading">
                <div><h3>Monitoring Activity</h3><p>Recorded response time across recent checks</p></div>

              </div>
              <div className="chart-legend"><span><i className="legend-blue"></i> Response time (ms)</span></div>
              <div className="chart">
                <div className="chart-y-labels"><span>{Math.round(maxResponse)} ms</span><span>{Math.round(maxResponse * 0.75)}</span><span>{Math.round(maxResponse * 0.5)}</span><span>{Math.round(maxResponse * 0.25)}</span><span>0</span></div>
                <div className="chart-bars">
                  {bars.length === 0 ? <div>No monitoring history recorded yet.</div> : bars.map((item, index) => <div className="bar-column" key={index}><div className="bar" title={item.responseTime === null ? "Response time unavailable" : `${item.responseTime} ms`} style={{ height: `${item.height}%` }}></div></div>)}
                </div>
              </div>
              <div className="chart-x-labels"><span>Older</span><span>Recent checks</span><span>Latest</span></div>
            </section>

            <section className="panel health-panel">
              <div className="panel-heading"><div><h3>System Health</h3><p>Current infrastructure status</p></div><span className="health-symbol">?</span></div>
              <div className="health-score">{uptime === null ? '—' : uptime}<span>{uptime === null ? '' : '%'}</span></div>
              <div className="health-caption">Recorded monitoring uptime</div>
              <div className="health-track"><div style={{ width: `${uptime ?? 0}%` }}></div></div>
              <div className="health-row"><span><i className="dot green-dot"></i> Healthy services</span><strong>{serviceStats.healthy}</strong></div>
              <div className="health-row"><span><i className="dot yellow-dot"></i> Unknown services</span><strong>{serviceStats.unknown}</strong></div>
              <div className="health-row"><span><i className="dot red-dot"></i> Unhealthy services</span><strong>{serviceStats.unhealthy}</strong></div>
            </section>
          </div>

          <section id="services" className="panel services-panel">
            <div className="panel-heading">
              <div><h3>Monitored Services</h3><p>Live health status from registered services</p></div>
              <span className="period-tag">{services.length} REGISTERED</span>
            </div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>SERVICE NAME</th><th>TYPE</th><th>STATUS</th><th>RESPONSE TIME</th><th>UPTIME</th></tr></thead>
                <tbody>
                  {services.length === 0 ? (
                    <tr><td colSpan={5}>No services registered yet.</td></tr>
                  ) : services.map(service => {
                    const serviceMetric = summary.service_metrics.find(item => item.service_id === service.id)
                    const status = service.status.toLowerCase()
                    const statusLabel = status.charAt(0).toUpperCase() + status.slice(1)
                    const statusClass = status === 'healthy' ? 'status-healthy' : status === 'unhealthy' ? 'status-warning' : 'status-warning'

                    return (
                      <tr key={service.id}>
                        <td><strong>{service.name}</strong></td>
                        <td className="muted">{service.service_type}</td>
                        <td><span className={`status-pill ${statusClass}`}><i></i>{statusLabel}</span></td>
                        <td>{serviceMetric?.average_response_time_ms == null ? '—' : `${serviceMetric.average_response_time_ms} ms`}</td>
                        <td className="uptime-cell">{serviceMetric?.uptime_percentage == null ? '—' : `${serviceMetric.uptime_percentage}%`}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section id="incidents" className="panel incidents-panel">
            <div className="panel-heading"><div><h3>Recent Incidents</h3><p>Latest events retrieved from backend</p></div><span className="period-tag">{incidents.length} EVENTS</span></div>
            {incidents.length === 0 ? (
              <p>No incidents recorded. Your system has no incident entries yet.</p>
            ) : incidents.map(incident => {
              const analysis = analysisByIncident[incident.id]
              const isAnalyzing = analyzingIncidentId === incident.id

              return (
                <div className="incident-item" key={incident.id}>
                  <div className="incident-row">
                    <div className="incident-alert">!</div>
                    <div className="incident-details">
                      <strong>{incident.title || incident.description || 'System incident'}</strong>
                      <small>{incident.status} · {formatTime(incident.created_at)}</small>
                    </div>
                    <span className={`severity ${incident.severity.toLowerCase()}`}>{incident.severity}</span>
                    <button
                      className="ai-analyze-button"
                      onClick={() => handleAnalyze(incident.id)}
                      disabled={isAnalyzing}
                    >
                      {isAnalyzing ? 'Analyzing...' : analysis ? 'Re-analyze' : 'Analyze with AI'}
                    </button>
                  </div>

                  {analysisErrors[incident.id] && (
                    <p className="ai-analysis-error">{analysisErrors[incident.id]}</p>
                  )}

                  {analysis && (
                    <div className="ai-analysis-card">
                      <div className="ai-analysis-header">
                        <strong>AI ROOT CAUSE ANALYSIS</strong>
                        <span>{analysis.analysis_type === 'ollama_rag' ? 'LLAMA 3.2 | AI + KNOWLEDGE BASE' : analysis.analysis_type === 'ollama_llm' ? 'LLAMA 3.2 | LOCAL AI' : 'RULE-BASED FALLBACK'}</span>
                      </div>
                      <h4>{analysis.root_cause}</h4>
                      <p className="ai-confidence">Confidence: {Math.round(analysis.confidence * 100)}%</p>
                      <div className="ai-evidence">
                        <strong>Evidence</strong>
                        <p>HTTP Status: {analysis.evidence.http_status ?? 'Unavailable'}</p>
                        <p>Response Time: {analysis.evidence.response_time_ms == null ? 'Unavailable' : `${analysis.evidence.response_time_ms} ms`}</p>
                        <p>Error: {analysis.evidence.error_message || 'None recorded'}</p>
                      </div>
                      <div className="ai-recommendation">
                        <strong>Recommended Investigation</strong>
                        <p>{analysis.recommendation}</p>
                      </div>
                      {analysis.knowledge_references && analysis.knowledge_references.length > 0 && (
                        <div className="ai-evidence">
                          <strong>Knowledge Base References</strong>
                          {analysis.knowledge_references.map(article => (
                            <p key={article.article_id}>
                              Article {article.article_id} | {article.title} ({article.category})
                            </p>
                          ))}
                        </div>
                      )}
                      <p className="ai-human-approval">
                        Human approval required before any remediation. Verify AI suggestions against system evidence.
                      </p>
                    </div>
                  )}
                </div>
              )
            })}
          </section>

          <section id="remediations" className="panel remediations-panel">
            <div className="panel-heading">
              <div>
                <h3>Remediations Management</h3>
                <p>Review and manage proposed recovery actions</p>
              </div>
              <button className="refresh-button" onClick={() => void loadRemediations()}>
                Refresh
              </button>
            </div>

            {remediationError && <p className="ai-analysis-error">{remediationError}</p>}
            {executionMessage && <p className="remediation-warning">{executionMessage}</p>}

            {remediationLoading ? (
              <p>Loading remediation requests...</p>
            ) : remediations.length === 0 ? (
              <p>No remediation requests found.</p>
            ) : remediations.map(item => (
              <div className="remediation-item" key={item.id}>
                <div className="remediation-details">
                  <strong>Remediation #{item.id}</strong>
                  <span>Incident #{item.incident_id} · {item.action}</span>
                  <small>Requested: {formatTime(item.created_at)}</small>
                </div>
                <span className={`remediation-status ${item.status}`}>
                  {item.status.replaceAll('_', ' ')}
                </span>

                <div className="remediation-actions">
                  {item.status === 'pending_approval' && (
                    <>
                      <button
                        className="ai-analyze-button"
                        disabled={remediationBusyId === item.id}
                        onClick={() => void handleRemediationReview(item.id, 'approve')}
                      >
                        Approve
                      </button>
                      <button
                        className="remediation-reject-button"
                        disabled={remediationBusyId === item.id}
                        onClick={() => void handleRemediationReview(item.id, 'reject')}
                      >
                        Reject
                      </button>
                    </>
                  )}

                  {item.status === 'approved' && (
                    <button
                      className="ai-analyze-button"
                      disabled={remediationBusyId === item.id}
                      onClick={() => void handleRemediationExecute(item.id)}
                    >
                      {remediationBusyId === item.id ? 'Executing...' : 'Execute dry-run'}
                    </button>
                  )}
                </div>
              </div>
            ))}

            <p className="remediation-warning">
              Execution is simulation-only. No real infrastructure changes are performed.
              Approval and execution require an administrator account.
            </p>
          </section>
          <section id="audit-logs" className="panel audit-logs-panel">
            <div className="panel-heading">
              <div>
                <h3>System Audit Logs</h3>
                <p>Track administrative actions and system activity</p>
              </div>
              <button className="refresh-button" onClick={() => void loadAuditLogs()}>
                Refresh
              </button>
            </div>

            {auditLogError && <p className="ai-analysis-error">{auditLogError}</p>}

            {auditLogLoading ? (
              <p>Loading audit logs...</p>
            ) : auditLogs.length === 0 ? (
              <p>No audit logs found.</p>
            ) : (
              <div className="audit-log-list">
                {auditLogs.map(item => (
                  <div className="audit-log-item" key={item.id}>
                    <div className="audit-log-main">
                      <strong>{item.action}</strong>
                      <span>{item.resource_type} · Resource #{item.resource_id ?? 'N/A'}</span>
                      <small>User ID: {item.user_id ?? 'System'} · {formatTime(item.created_at)}</small>
                    </div>
                    {item.details && <p>{typeof item.details === "string" ? item.details : JSON.stringify(item.details)}</p>}
                  </div>
                ))}
              </div>
            )}
            <p className="audit-log-note">Showing the latest 100 records. Administrator access required.</p>
          </section>
          <footer>© 2026 NexOps AI <span>Intelligent IT Operations Platform</span><span>Built for reliability.</span></footer>
        </section>
      </main>
    </div>
  )
}

export default Dashboard
