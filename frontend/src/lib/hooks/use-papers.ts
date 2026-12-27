'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { papersApi } from '@/lib/api/papers'
import { QUERY_KEYS } from '@/lib/api/query-client'
import { useTranslation } from '@/lib/hooks/use-translation'

export function useNotebookPaperMetadata(notebookId?: string) {
  return useQuery({
    queryKey: QUERY_KEYS.paperMetadata(notebookId),
    queryFn: () => papersApi.listMetadata(notebookId),
    enabled: Boolean(notebookId),
  })
}

export function useImportArxiv(notebookId?: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (payload: { identifier: string; download_pdf?: boolean; paper_tags?: string[] }) =>
      papersApi.importArxiv({ ...payload, notebook_id: notebookId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
      queryClient.invalidateQueries({ queryKey: ['papers', 'metadata'] })
      toast.success(t('research.importSuccess'))
    },
    onError: () => {
      toast.error(t('research.importFailed'))
    },
  })
}

export function useImportDoi(notebookId?: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (payload: { identifier: string; download_pdf?: boolean; paper_tags?: string[] }) =>
      papersApi.importDoi({ ...payload, notebook_id: notebookId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
      queryClient.invalidateQueries({ queryKey: ['papers', 'metadata'] })
      toast.success(t('research.importSuccess'))
    },
    onError: () => {
      toast.error(t('research.importFailed'))
    },
  })
}

export function useImportBibtex(notebookId?: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (payload: { bibtex_content: string; paper_tags?: string[] }) =>
      papersApi.importBibtex({ ...payload, notebook_id: notebookId }),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
      queryClient.invalidateQueries({ queryKey: ['papers', 'metadata'] })
      toast.success(t('research.bibtexImported', { count: data.count }))
    },
    onError: () => {
      toast.error(t('research.importFailed'))
    },
  })
}

export function useEnrichPaperMetadata() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (sourceId: string) => papersApi.enrichMetadata(sourceId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['papers', 'metadata'] })
      toast.success(t('research.enrichSuccess'))
    },
    onError: () => {
      toast.error(t('research.enrichFailed'))
    },
  })
}
