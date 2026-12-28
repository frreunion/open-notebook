import apiClient from './client'
import type {
  MatrixCellResponse,
  MatrixColumn,
  MatrixDetailResponse,
  MatrixExtractResponse,
  MatrixResponse,
  RelatedWorkResponse,
} from '@/lib/types/research'

export const matrixApi = {
  listMatrices: async (notebookId: string) => {
    const response = await apiClient.get<MatrixResponse[]>('/matrices', {
      params: { notebook_id: notebookId },
    })
    return response.data
  },

  createMatrix: async (data: {
    notebook_id: string
    name: string
    description?: string | null
    columns?: MatrixColumn[]
  }) => {
    const response = await apiClient.post<MatrixDetailResponse>('/matrices', data)
    return response.data
  },

  getMatrix: async (matrixId: string) => {
    const response = await apiClient.get<MatrixDetailResponse>(`/matrices/${matrixId}`)
    return response.data
  },

  updateMatrix: async (
    matrixId: string,
    data: { name?: string; description?: string | null; columns?: MatrixColumn[] }
  ) => {
    const response = await apiClient.put<MatrixResponse>(`/matrices/${matrixId}`, data)
    return response.data
  },

  deleteMatrix: async (matrixId: string) => {
    const response = await apiClient.delete<{ deleted: boolean; id: string }>(`/matrices/${matrixId}`)
    return response.data
  },

  updateCell: async (
    matrixId: string,
    data: { source_id: string; column_key: string; value: string; evidence?: string | null }
  ) => {
    const response = await apiClient.put<MatrixCellResponse>(`/matrices/${matrixId}/cells`, data)
    return response.data
  },

  extract: async (
    matrixId: string,
    data: {
      source_ids: string[]
      column_keys?: string[]
      overwrite_manual?: boolean
      async_processing?: boolean
    }
  ) => {
    const response = await apiClient.post<MatrixExtractResponse>(`/matrices/${matrixId}/extract`, data)
    return response.data
  },

  exportMatrix: async (
    matrixId: string,
    data: {
      format: 'latex' | 'markdown' | 'csv'
      source_ids?: string[]
      column_keys?: string[]
      two_column?: boolean
    }
  ) => {
    const response = await apiClient.post<{ format: string; content: string }>(
      `/matrices/${matrixId}/export`,
      data
    )
    return response.data
  },

  draftRelatedWork: async (
    matrixId: string,
    data: {
      research_topic: string
      key_differences: string
      source_ids?: string[]
      language: string
      save_as_note: boolean
    }
  ) => {
    const response = await apiClient.post<RelatedWorkResponse>(
      `/matrices/${matrixId}/related-work`,
      data
    )
    return response.data
  },
}
