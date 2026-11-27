const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export interface LoginResponse {
  access_token: string
  token_type: string
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Login failed')
  }

  sessionStorage.setItem('nexops_token', data.access_token)
  return data
}

export async function getDashboardSummary() {
  const token = sessionStorage.getItem('nexops_token')

  const response = await fetch(`${API_BASE_URL}/dashboard/summary`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!response.ok) {
    throw new Error(response.status === 401 ? 'Please login again' : 'Dashboard request failed')
  }

  return response.json()
}

export async function apiRequest<T>(path: string): Promise<T> {
  const token = sessionStorage.getItem('nexops_token')

  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!response.ok) {
    throw new Error(response.status === 401 ? 'Please login again' : `API request failed: ${response.status}`)
  }

  return response.json()
}

export async function getServices() {
  return apiRequest<{ total: number; services: Array<{
    id: number
    name: string
    service_type: string
    endpoint_url: string
    environment: string
    status: string
    organization_id: number
  }> }>('/services/')
}

export async function getIncidents() {
  return apiRequest<{ total: number; incidents: Array<{
    id: number
    title?: string
    description?: string
    severity: string
    status: string
    created_at: string
  }> }>('/incidents/')
}


export interface MonitoringHistory {
  service_id: number
  service_name: string
  total_records: number
  history: Array<{
    id: number
    status: string
    http_status: number | null
    response_time_ms: number | null
    error_message: string | null
    checked_at: string
  }>
}

export async function getMonitoringHistory(serviceId: number) {
  return apiRequest<MonitoringHistory>(`/monitoring/history/${serviceId}`)
}

export interface AIAnalysis {
  incident_id: number
  root_cause: string
  confidence: number
  evidence: {
    http_status: number | null
    error_message: string | null
    response_time_ms: number | null
  }
  recommendation: string
  requires_human_approval: boolean
  analysis_type: string
  knowledge_references?: {
    article_id: number
    title: string
    category: string
  }[]
}

export async function analyzeIncident(incidentId: number): Promise<AIAnalysis> {
  return apiRequest<AIAnalysis>(`/ai/analyze/${incidentId}`)
}


export async function apiPost<T>(path: string, body: object = {}): Promise<T> {
  const token = sessionStorage.getItem('nexops_token')

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || `API request failed: ${response.status}`)
  }

  return data
}


export interface Remediation {
  id: number
  incident_id: number
  action: string
  status: string
  requested_by: number
  reviewed_by: number | null
  created_at: string
}

export async function getRemediations() {
  return apiRequest<{ total: number; remediations: Remediation[] }>('/remediations/')
}

export async function approveRemediation(id: number, note = '') {
  return apiPost(`/remediation-approvals/${id}/approve`, { note })
}

export async function rejectRemediation(id: number, note = '') {
  return apiPost(`/remediation-approvals/${id}/reject`, { note })
}

export async function executeRemediation(id: number) {
  return apiPost<{
    message: string
    remediation_id: number
    status: string
    execution: Record<string, unknown>
    warning: string
  }>(`/remediation-execution/${id}/execute`)
}


export interface AuditLog {
  id: number
  user_id: number | null
  action: string
  resource_type: string
  resource_id: number | null
  details: string | null
  created_at: string
}

export async function getAuditLogs() {
  return apiRequest<{ total: number; audit_logs: AuditLog[] }>('/audit-logs/')
}
