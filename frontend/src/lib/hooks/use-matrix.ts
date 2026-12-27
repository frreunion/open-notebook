'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { matrixApi } from '@/lib/api/matrix'
import { QUERY_KEYS } from '@/lib/api/query-client'
import { useTranslation } from '@/lib/hooks/use-translation'
import type { MatrixColumn } from '@/lib/types/research'

export function useMatrices(notebookId: string) {
  return useQuery({
    queryKey: QUERY_KEYS.matrices(notebookId),
    queryFn: () => matrixApi.listMatrices(notebookId),
    enabled: Boolean(notebookId),
  })
}

export function useMatrixDetail(matrixId?: string | null) {
  return useQuery({
    queryKey: QUERY_KEYS.matrix(matrixId ?? ''),
    queryFn: () => matrixApi.getMatrix(matrixId!),
    enabled: Boolean(matrixId),
  })
}

export function useCreateMatrix(notebookId: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (data: { name: string; description?: string | null; columns?: MatrixColumn[] }) =>
      matrixApi.createMatrix({ ...data, notebook_id: notebookId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrices(notebookId) })
      toast.success(t('research.matrixCreated'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useUpdateMatrix(notebookId: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: ({
      matrixId,
      data,
    }: {
      matrixId: string
      data: { name?: string; description?: string | null; columns?: MatrixColumn[] }
    }) => matrixApi.updateMatrix(matrixId, data),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrices(notebookId) })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrix(vars.matrixId) })
      toast.success(t('research.matrixUpdated'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useDeleteMatrix(notebookId: string) {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (matrixId: string) => matrixApi.deleteMatrix(matrixId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrices(notebookId) })
      toast.success(t('research.matrixDeleted'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useUpdateMatrixCell() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: ({
      matrixId,
      data,
    }: {
      matrixId: string
      data: { source_id: string; column_key: string; value: string; evidence?: string | null }
    }) => matrixApi.updateCell(matrixId, data),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrix(vars.matrixId) })
      toast.success(t('research.cellSaved'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useExtractMatrixCells() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: ({
      matrixId,
      data,
    }: {
      matrixId: string
      data: {
        source_ids: string[]
        column_keys?: string[]
        overwrite_manual?: boolean
        async_processing?: boolean
      }
    }) => matrixApi.extract(matrixId, data),
    onSuccess: (res, vars) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.matrix(vars.matrixId) })
      toast.success(
        res.status === 'queued'
          ? t('research.extractionQueued')
          : t('research.extractionCompleted')
      )
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}
