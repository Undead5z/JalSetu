import type { Dataset, GroundwaterWell, HydrometeorologicalStation, MonitoringStation, Observation, Region, WaterBody } from '../types/environment'

export type ApiResponse<T> = { data: T; meta: Record<string, unknown> }
export type ApiError = { code: string; message: string; details?: Record<string, unknown> }

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1'

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<ApiResponse<T>> {
  const response = await fetch(`${apiBaseUrl}${path}`, { ...init, headers: { Accept: 'application/json', ...init?.headers } })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const error = body?.error ?? body?.detail ?? { code: 'request_failed', message: 'The service could not complete this request.' }
    throw error as ApiError
  }
  return body as ApiResponse<T>
}

export type HealthStatus = { status: string; service: string; environment: string }
export const getHealth = () => apiRequest<HealthStatus>('/health')
export const getRegions = () => apiRequest<Region[]>('/regions')
export const getWaterBodies = () => apiRequest<WaterBody[]>('/water-bodies')
export const getMonitoringStations = () => apiRequest<MonitoringStation[]>('/monitoring-stations')
export const getHydrometeorologicalStations = () => apiRequest<HydrometeorologicalStation[]>('/hydrometeorological-stations')
export const getDatasets = () => apiRequest<Dataset[]>('/datasets')
export const getSurfaceWaterObservations = () => apiRequest<Observation[]>('/surface-water/observations')
export const getGroundwaterObservations = () => apiRequest<Observation[]>('/groundwater/observations')
export const getGroundwaterWells = () => apiRequest<GroundwaterWell[]>('/groundwater-wells')
export const getRainfallObservations = (query = '') => apiRequest<Observation[]>(`/rainfall/observations${query ? `?${query}` : ''}`)
export type SurfaceWaterComparison = { reference_id: number; newer_id: number; reference_date: string; newer_date: string; reference_area_ha: number | null; newer_area_ha: number | null; absolute_change_ha: number | null; percentage_change: number | null; warning: string | null }
export const getSurfaceWaterComparison = (referenceId: number, newerId: number) => apiRequest<SurfaceWaterComparison>(`/surface-water/comparison?reference_id=${referenceId}&newer_id=${newerId}`)
export type CommonFootprintComparison = { status: string; baseline_period: string; comparison_period: string; areas_km2: Record<string, number>; coverage_percent: Record<string, number | null>; percentage_difference: number | null; transitions: Record<string, { pixels: number; km2: number }>; sources: Record<string, string>; methodology: Record<string, string> }
export const getCommonFootprintComparison = (regionId: number, baselineYear: string, comparisonYear: string, month: string) => apiRequest<CommonFootprintComparison>(`/surface-water/common-footprint-comparison?region_id=${regionId}&baseline_year=${baselineYear}&comparison_year=${comparisonYear}&month=${Number(month)}`)
export type AiAssessmentRequest={findings:{code:string;title:string;evidence_ids:string[];limitations:string[]}[];evidence:{evidence_id:string;source_identifier:string;observation_date:string;value:number;unit:string;limitation?:string}[];quality_limitations:string[]}
export const getAiAssessment=(payload:AiAssessmentRequest)=>apiRequest<Record<string,unknown>>('/intelligence/ai-assessment',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
