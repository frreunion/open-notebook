import apiClient from './client'
import type {
  ExperimentGroupCreateRequest,
  ExperimentGroupResponse,
  ExperimentRunCreateRequest,
  ExperimentRunResponse,
  ExperimentRunUpdateRequest,
  ExtractBaselineResponse,
  MetricDefinition,
} from '@/lib/types/research'

export const experimentsApi = {
  listGroups: async (notebookId?: string) => {
    const response = await apiClient.get<ExperimentGroupResponse[]>('/experiments/groups', {
      params: notebookId ? { notebook_id: notebookId } : undefined,
    })
    return response.data
  },

  createGroup: async (data: ExperimentGroupCreateRequest) => {
    const response = await apiClient.post<ExperimentGroupResponse>('/experiments/groups', data)
    return response.data
  },

  updateGroup: async (
    groupId: string,
    data: {
      name?: string
      description?: string | null
      primary_metrics?: MetricDefinition[]
      ablation_factors?: string[]
    }
  ) => {
    const response = await apiClient.put<ExperimentGroupResponse>(`/experiments/groups/${groupId}`, data)
    return response.data
  },

  deleteGroup: async (groupId: string) => {
    const response = await apiClient.delete<{ deleted: boolean; id: string }>(`/experiments/groups/${groupId}`)
    return response.data
  },

  getIngestSnippet: async (groupId: string) => {
    const response = await apiClient.get<{ group_id: string; snippet: string }>(
      `/experiments/groups/${groupId}/ingest-snippet`
    )
    return response.data
  },

  listRuns: async (params?: {
    notebook_id?: string
    group_id?: string
    status?: string
    run_type?: string
  }) => {
    const response = await apiClient.get<ExperimentRunResponse[]>('/experiments/runs', { params })
    return response.data
  },

  createRun: async (data: ExperimentRunCreateRequest) => {
    const response = await apiClient.post<ExperimentRunResponse>('/experiments/runs', data)
    return response.data
  },

  updateRun: async (runId: string, data: ExperimentRunUpdateRequest) => {
    const response = await apiClient.put<ExperimentRunResponse>(`/experiments/runs/${runId}`, data)
    return response.data
  },

  deleteRun: async (runId: string) => {
    const response = await apiClient.delete<{ deleted: boolean; id: string }>(`/experiments/runs/${runId}`)
    return response.data
  },

  cloneRun: async (runId: string) => {
    const response = await apiClient.post<ExperimentRunResponse>(`/experiments/runs/${runId}/clone`)
    return response.data
  },

  importRuns: async (data: {
    group_id: string
    notebook_id: string
    format: 'csv' | 'json'
    content: string
  }) => {
    const response = await apiClient.post<ExperimentRunResponse[]>('/experiments/runs/import', data)
    return response.data
  },

  extractFromSource: async (data: {
    source_id: string
    group_id?: string
    notebook_id?: string
    create_records: boolean
  }) => {
    const response = await apiClient.post<ExtractBaselineResponse>('/experiments/extract-from-source', data)
    return response.data
  },

  exportExperiments: async (data: {
    run_ids: string[]
    group_id?: string
    format: 'latex' | 'markdown' | 'csv'
    include_ablation?: boolean
    include_compute?: boolean
    highlight_best?: boolean
    two_column?: boolean
    caption?: string
    label?: string
  }) => {
    const response = await apiClient.post<{ format: string; content: string }>('/experiments/export', data)
    return response.data
  },

  draftAnalysis: async (data: {
    run_ids: string[]
    group_id?: string
    notebook_id?: string
    section_type: 'setup' | 'main_results' | 'ablation'
    language: string
    save_as_note: boolean
  }) => {
    const response = await apiClient.post<{ draft: string; note_id?: string | null }>(
      '/experiments/draft-analysis',
      data
    )
    return response.data
  },
}
