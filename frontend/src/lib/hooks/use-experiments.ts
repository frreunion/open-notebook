'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { experimentsApi } from '@/lib/api/experiments'
import { QUERY_KEYS } from '@/lib/api/query-client'
import { useTranslation } from '@/lib/hooks/use-translation'
import type {
  ExperimentGroupCreateRequest,
  ExperimentRunCreateRequest,
  ExperimentRunUpdateRequest,
  MetricDefinition,
} from '@/lib/types/research'

export function useExperimentGroups(notebookId?: string) {
  return useQuery({
    queryKey: QUERY_KEYS.experimentGroups(notebookId),
    queryFn: () => experimentsApi.listGroups(notebookId),
  })
}

export function useExperimentRuns(params?: {
  notebook_id?: string
  group_id?: string
  status?: string
  run_type?: string
}) {
  return useQuery({
    queryKey: [
      ...QUERY_KEYS.experimentRuns(params?.notebook_id, params?.group_id),
      params?.status ?? 'all',
      params?.run_type ?? 'all',
    ],
    queryFn: () => experimentsApi.listRuns(params),
  })
}

export function useCreateExperimentGroup() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (data: ExperimentGroupCreateRequest) => experimentsApi.createGroup(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'groups'] })
      toast.success(t('research.groupSaved'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useUpdateExperimentGroup() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: ({
      groupId,
      data,
    }: {
      groupId: string
      data: {
        name?: string
        description?: string | null
        primary_metrics?: MetricDefinition[]
        ablation_factors?: string[]
      }
    }) => experimentsApi.updateGroup(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'groups'] })
      toast.success(t('research.groupSaved'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useDeleteExperimentGroup() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (groupId: string) => experimentsApi.deleteGroup(groupId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments'] })
      toast.success(t('research.groupDeleted'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useCreateExperimentRun() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (data: ExperimentRunCreateRequest) => experimentsApi.createRun(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
      toast.success(t('research.runSaved'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useUpdateExperimentRun() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: ({ runId, data }: { runId: string; data: ExperimentRunUpdateRequest }) =>
      experimentsApi.updateRun(runId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
      toast.success(t('research.runSaved'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useDeleteExperimentRun() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (runId: string) => experimentsApi.deleteRun(runId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
      toast.success(t('research.runDeleted'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useCloneExperimentRun() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (runId: string) => experimentsApi.cloneRun(runId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
      toast.success(t('research.runCloned'))
    },
    onError: () => toast.error(t('research.actionFailed')),
  })
}

export function useImportExperimentRuns() {
  const queryClient = useQueryClient()
  const { t } = useTranslation()
  return useMutation({
    mutationFn: (data: {
      group_id: string
      notebook_id: string
      format: 'csv' | 'json'
      content: string
    }) => experimentsApi.importRuns(data),
    onSuccess: (rows) => {
      queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
      toast.success(t('research.runsImported', { count: rows.length }))
    },
    onError: () => toast.error(t('research.importFailed')),
  })
}
