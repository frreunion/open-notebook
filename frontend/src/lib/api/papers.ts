import apiClient from './client'
import type {
  BibtexBatchImportResponse,
  NotebookBibtexResponse,
  PaperImportResponse,
  PaperMetadataResponse,
} from '@/lib/types/research'

export const papersApi = {
  listMetadata: async (notebookId?: string) => {
    const response = await apiClient.get<PaperMetadataResponse[]>('/papers/metadata', {
      params: notebookId ? { notebook_id: notebookId } : undefined,
    })
    return response.data
  },

  getMetadata: async (sourceId: string) => {
    const response = await apiClient.get<PaperMetadataResponse>(`/papers/metadata/${sourceId}`)
    return response.data
  },

  enrichMetadata: async (sourceId: string) => {
    const response = await apiClient.post<PaperMetadataResponse>(`/papers/metadata/${sourceId}/enrich`)
    return response.data
  },

  importArxiv: async (payload: {
    identifier: string
    notebook_id?: string
    download_pdf?: boolean
    embed?: boolean
    paper_tags?: string[]
  }) => {
    const response = await apiClient.post<PaperImportResponse>('/papers/import/arxiv', payload)
    return response.data
  },

  importDoi: async (payload: {
    identifier: string
    notebook_id?: string
    download_pdf?: boolean
    embed?: boolean
    paper_tags?: string[]
  }) => {
    const response = await apiClient.post<PaperImportResponse>('/papers/import/doi', payload)
    return response.data
  },

  importBibtex: async (payload: {
    bibtex_content: string
    notebook_id?: string
    embed?: boolean
    paper_tags?: string[]
  }) => {
    const response = await apiClient.post<BibtexBatchImportResponse>('/papers/import/bibtex', payload)
    return response.data
  },

  exportNotebookBibtex: async (notebookId: string) => {
    const response = await apiClient.get<NotebookBibtexResponse>(`/notebooks/${notebookId}/bibtex`, {
      params: { format: 'json' },
    })
    return response.data
  },
}
