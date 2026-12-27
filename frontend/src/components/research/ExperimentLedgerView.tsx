'use client'

import { useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Check,
  Copy,
  FileCode2,
  FileDown,
  FlaskConical,
  MessageSquarePlus,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
import { LoadingSpinner } from '@/components/common/LoadingSpinner'
import {
  useCloneExperimentRun,
  useCreateExperimentGroup,
  useDeleteExperimentGroup,
  useDeleteExperimentRun,
  useExperimentGroups,
  useExperimentRuns,
} from '@/lib/hooks/use-experiments'
import { useTranslation } from '@/lib/hooks/use-translation'
import type { SourceListResponse } from '@/lib/types/api'
import type { NoteContextMode } from '@/lib/types/notebook-context'
import type {
  ExperimentGroupResponse,
  ExperimentRunResponse,
  ExperimentRunStatus,
  ExperimentRunType,
  MetricDefinition,
} from '@/lib/types/research'
import { ExperimentRunDialog } from './ExperimentRunDialog'
import { ExperimentExportDialog } from './ExperimentExportDialog'
import { ExperimentIngestDialog } from './ExperimentIngestDialog'
import { ExtractBaselineDialog } from './ExtractBaselineDialog'
import { DraftAnalysisDialog } from './DraftAnalysisDialog'
import { cn } from '@/lib/utils'

const STATUS_BADGE_CLASSES: Record<ExperimentRunStatus, string> = {
  planned: 'bg-muted text-muted-foreground',
  running: 'bg-teal-tint text-teal',
  matched: 'bg-fern-tint text-fern-deep',
  completed: 'bg-sage-tint text-sage',
  failed: 'bg-destructive-tint text-destructive',
  discarded: 'bg-warn-tint text-warn',
}

const STATUS_LABELS: Record<ExperimentRunStatus, string> = {
  planned: 'research.statusPlanned',
  running: 'research.statusRunning',
  matched: 'research.statusMatched',
  completed: 'research.statusCompleted',
  failed: 'research.statusFailed',
  discarded: 'research.statusDiscarded',
}

const TYPE_LABELS: Record<ExperimentRunType, string> = {
  reproduction: 'research.typeReproduction',
  baseline: 'research.typeBaseline',
  ablation: 'research.typeAblation',
  proposed: 'research.typeProposed',
  hpo: 'research.typeHpo',
}

interface ExperimentLedgerViewProps {
  notebookId: string
  sources: SourceListResponse[]
  experimentSelections: Record<string, NoteContextMode>
  onExperimentContextChange: (runId: string, mode: NoteContextMode) => void
}

export function ExperimentLedgerView({
  notebookId,
  sources,
  experimentSelections,
  onExperimentContextChange,
}: ExperimentLedgerViewProps) {
  const { t } = useTranslation()
  const { data: groups = [], isLoading: groupsLoading } = useExperimentGroups(notebookId)
  const [activeGroupId, setActiveGroupId] = useState<string>('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [selectedRunIds, setSelectedRunIds] = useState<string[]>([])

  const [groupDialogOpen, setGroupDialogOpen] = useState(false)
  const [groupName, setGroupName] = useState('')
  const [groupDesc, setGroupDesc] = useState('')
  const [groupMetricsText, setGroupMetricsText] = useState('Acc, F1')
  const [groupAblationText, setGroupAblationText] = useState('')

  const [runDialogOpen, setRunDialogOpen] = useState(false)
  const [editingRun, setEditingRun] = useState<ExperimentRunResponse | null>(null)
  const [exportOpen, setExportOpen] = useState(false)
  const [ingestOpen, setIngestOpen] = useState(false)
  const [extractOpen, setExtractOpen] = useState(false)
  const [draftOpen, setDraftOpen] = useState(false)

  const createGroup = useCreateExperimentGroup()
  const deleteGroup = useDeleteExperimentGroup()
  const deleteRun = useDeleteExperimentRun()
  const cloneRun = useCloneExperimentRun()

  useEffect(() => {
    if (groups.length > 0 && !groups.some((g) => g.id === activeGroupId)) {
      setActiveGroupId(groups[0].id)
    } else if (groups.length === 0) {
      setActiveGroupId('')
    }
  }, [groups, activeGroupId])

  const activeGroup: ExperimentGroupResponse | undefined = groups.find(
    (g) => g.id === activeGroupId
  )

  const { data: runs = [], isLoading: runsLoading } = useExperimentRuns({
    notebook_id: notebookId,
    group_id: activeGroupId || undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
    run_type: typeFilter !== 'all' ? typeFilter : undefined,
  })

  const metricColumns = useMemo(() => {
    const cols: string[] = []
    for (const m of activeGroup?.primary_metrics ?? []) {
      if (m.name && !cols.includes(m.name)) cols.push(m.name)
    }
    for (const run of runs) {
      for (const k of Object.keys(run.metrics ?? {})) {
        if (!cols.includes(k)) cols.push(k)
      }
      for (const k of Object.keys(run.reported_metrics ?? {})) {
        if (!cols.includes(k)) cols.push(k)
      }
    }
    return cols
  }, [activeGroup, runs])

  const ablationColumns = useMemo(() => {
    const cols: string[] = [...(activeGroup?.ablation_factors ?? [])]
    for (const run of runs) {
      for (const k of Object.keys(run.ablation_flags ?? {})) {
        if (!cols.includes(k)) cols.push(k)
      }
    }
    return cols
  }, [activeGroup, runs])

  const handleCreateGroup = async () => {
    if (!groupName.trim()) return
    const primary_metrics: MetricDefinition[] = groupMetricsText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
      .map((name) => ({
        name,
        higher_is_better: !/(loss|err|ppl|latency|wer|mae|rmse|fid)/i.test(name),
        decimals: 2,
      }))
    const ablation_factors = groupAblationText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    const created = await createGroup.mutateAsync({
      notebook_id: notebookId,
      name: groupName.trim(),
      description: groupDesc.trim() || null,
      primary_metrics,
      ablation_factors,
    })
    setActiveGroupId(created.id)
    setGroupName('')
    setGroupDesc('')
    setGroupAblationText('')
    setGroupDialogOpen(false)
  }

  const targetRunIds = selectedRunIds.length > 0 ? selectedRunIds : runs.map((r) => r.id)

  const toggleRunSelection = (runId: string, checked: boolean) => {
    setSelectedRunIds((prev) =>
      checked ? (prev.includes(runId) ? prev : [...prev, runId]) : prev.filter((id) => id !== runId)
    )
  }

  return (
    <div className="flex flex-col lg:flex-row gap-4 h-full min-h-0">
      <Card className="w-full lg:w-64 shrink-0 flex flex-col">
        <CardHeader className="pb-3 flex flex-row items-center justify-between space-y-0">
          <CardTitle className="text-sm font-semibold">{t('research.experimentGroups')}</CardTitle>
          <Button size="sm" variant="outline" onClick={() => setGroupDialogOpen(true)}>
            <Plus className="h-3.5 w-3.5 me-1" />
            {t('common.add')}
          </Button>
        </CardHeader>
        <CardContent className="space-y-1.5 flex-1 overflow-y-auto">
          {groupsLoading ? (
            <div className="flex justify-center py-6">
              <LoadingSpinner size="sm" />
            </div>
          ) : groups.length === 0 ? (
            <p className="text-xs text-muted-foreground py-4">{t('research.noGroupsYet')}</p>
          ) : (
            groups.map((group) => (
              <div
                key={group.id}
                className={cn(
                  'flex items-center justify-between rounded-md px-2.5 py-2 text-sm cursor-pointer border transition-colors',
                  group.id === activeGroupId
                    ? 'bg-fern-tint text-fern-deep border-fern/30 font-medium'
                    : 'border-transparent hover:bg-muted/60 text-foreground'
                )}
                onClick={() => {
                  setActiveGroupId(group.id)
                  setSelectedRunIds([])
                }}
              >
                <span className="truncate">{group.name}</span>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6 text-destructive hover:text-destructive shrink-0"
                  onClick={(e) => {
                    e.stopPropagation()
                    void deleteGroup.mutateAsync(group.id)
                  }}
                >
                  <Trash2 className="h-3 w-3" />
                </Button>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card className="flex-1 min-w-0 flex flex-col">
        <CardHeader className="pb-3 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <FlaskConical className="h-4 w-4 text-fern shrink-0" />
              <CardTitle className="text-base truncate">
                {activeGroup ? activeGroup.name : t('research.experimentLedger')}
              </CardTitle>
            </div>
            {activeGroup && (
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  size="sm"
                  onClick={() => {
                    setEditingRun(null)
                    setRunDialogOpen(true)
                  }}
                >
                  <Plus className="h-3.5 w-3.5 me-1" />
                  {t('research.newRun')}
                </Button>
                <Button size="sm" variant="outline" onClick={() => setExtractOpen(true)}>
                  <Sparkles className="h-3.5 w-3.5 me-1 text-teal" />
                  {t('research.extractFromPaper')}
                </Button>
                <Button size="sm" variant="outline" onClick={() => setIngestOpen(true)}>
                  <Upload className="h-3.5 w-3.5 me-1" />
                  {t('research.ingestAndImport')}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={targetRunIds.length === 0}
                  onClick={() => setExportOpen(true)}
                >
                  <FileCode2 className="h-3.5 w-3.5 me-1" />
                  {t('research.exportLatex')}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={targetRunIds.length === 0}
                  onClick={() => setDraftOpen(true)}
                >
                  <FileDown className="h-3.5 w-3.5 me-1 text-teal" />
                  {t('research.draftAnalysis')}
                </Button>
              </div>
            )}
          </div>

          {activeGroup && (
            <div className="flex flex-wrap items-center gap-2">
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-36 h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{t('research.allStatuses')}</SelectItem>
                  <SelectItem value="planned">{t('research.statusPlanned')}</SelectItem>
                  <SelectItem value="running">{t('research.statusRunning')}</SelectItem>
                  <SelectItem value="matched">{t('research.statusMatched')}</SelectItem>
                  <SelectItem value="completed">{t('research.statusCompleted')}</SelectItem>
                  <SelectItem value="failed">{t('research.statusFailed')}</SelectItem>
                  <SelectItem value="discarded">{t('research.statusDiscarded')}</SelectItem>
                </SelectContent>
              </Select>
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="w-36 h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{t('research.allTypes')}</SelectItem>
                  <SelectItem value="reproduction">{t('research.typeReproduction')}</SelectItem>
                  <SelectItem value="baseline">{t('research.typeBaseline')}</SelectItem>
                  <SelectItem value="ablation">{t('research.typeAblation')}</SelectItem>
                  <SelectItem value="proposed">{t('research.typeProposed')}</SelectItem>
                  <SelectItem value="hpo">{t('research.typeHpo')}</SelectItem>
                </SelectContent>
              </Select>
              {selectedRunIds.length > 0 && (
                <Badge variant="secondary" className="text-xs">
                  {t('research.selectedRunsCount', { count: selectedRunIds.length })}
                </Badge>
              )}
            </div>
          )}
        </CardHeader>

        <CardContent className="flex-1 overflow-auto">
          {!activeGroup ? (
            <div className="flex flex-col items-center justify-center py-12 text-center gap-3">
              <FlaskConical className="h-8 w-8 text-muted-foreground" />
              <p className="text-sm text-muted-foreground">{t('research.createGroupPrompt')}</p>
              <Button size="sm" onClick={() => setGroupDialogOpen(true)}>
                <Plus className="h-3.5 w-3.5 me-1" />
                {t('research.newGroup')}
              </Button>
            </div>
          ) : runsLoading ? (
            <div className="flex justify-center py-12">
              <LoadingSpinner size="md" />
            </div>
          ) : runs.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-center gap-2">
              <p className="text-sm text-muted-foreground">{t('research.noRunsYet')}</p>
            </div>
          ) : (
            <div className="overflow-x-auto border border-border rounded-md">
              <table className="w-full text-xs border-collapse">
                <thead className="bg-muted/50 border-b border-border">
                  <tr>
                    <th className="p-2 text-start w-8">
                      <Checkbox
                        checked={runs.length > 0 && selectedRunIds.length === runs.length}
                        onCheckedChange={(checked) =>
                          setSelectedRunIds(checked === true ? runs.map((r) => r.id) : [])
                        }
                      />
                    </th>
                    <th className="p-2 text-start font-medium">{t('research.runName')}</th>
                    <th className="p-2 text-start font-medium">{t('research.statusLabel')}</th>
                    <th className="p-2 text-start font-medium">{t('research.modelName')}</th>
                    <th className="p-2 text-start font-medium">{t('research.dataset')}</th>
                    {ablationColumns.map((col) => (
                      <th key={col} className="p-2 text-center font-medium whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                    {metricColumns.map((col) => (
                      <th key={col} className="p-2 text-end font-mono font-medium whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                    <th className="p-2 text-center font-medium">{t('research.chatContext')}</th>
                    <th className="p-2 text-end font-medium">{t('common.actions')}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {runs.map((run) => {
                    const inChat = experimentSelections[run.id] === 'full'
                    return (
                      <tr key={run.id} className="hover:bg-muted/30">
                        <td className="p-2">
                          <Checkbox
                            checked={selectedRunIds.includes(run.id)}
                            onCheckedChange={(checked) =>
                              toggleRunSelection(run.id, checked === true)
                            }
                          />
                        </td>
                        <td className="p-2">
                          <div className="font-medium text-foreground">{run.name}</div>
                          <div className="text-[11px] text-muted-foreground flex items-center gap-1.5">
                            <span>{t(TYPE_LABELS[run.run_type])}</span>
                            {run.is_paper_reported && (
                              <Badge variant="outline" className="text-[10px] py-0 px-1">
                                {t('research.paperBadge')}
                              </Badge>
                            )}
                            {run.git_commit && (
                              <span className="font-mono">{run.git_commit.slice(0, 7)}</span>
                            )}
                          </div>
                        </td>
                        <td className="p-2">
                          <span
                            className={cn(
                              'inline-flex items-center rounded px-1.5 py-0.5 text-[11px] font-medium whitespace-nowrap',
                              STATUS_BADGE_CLASSES[run.status]
                            )}
                          >
                            {t(STATUS_LABELS[run.status])}
                          </span>
                        </td>
                        <td className="p-2 font-mono whitespace-nowrap">{run.model_name || '--'}</td>
                        <td className="p-2 whitespace-nowrap">{run.dataset || '--'}</td>
                        {ablationColumns.map((col) => (
                          <td key={col} className="p-2 text-center">
                            {run.ablation_flags?.[col] ? (
                              <Check className="h-3.5 w-3.5 text-fern mx-auto" />
                            ) : (
                              <span className="text-muted-foreground">—</span>
                            )}
                          </td>
                        ))}
                        {metricColumns.map((col) => {
                          const val =
                            run.metrics?.[col] ??
                            (run.is_paper_reported ? run.reported_metrics?.[col] : undefined)
                          const delta = run.metric_deltas?.[col]
                          return (
                            <td key={col} className="p-2 text-end font-mono whitespace-nowrap">
                              <div>{val !== undefined && val !== null ? String(val) : '--'}</div>
                              {delta !== undefined && (
                                <div
                                  className={cn(
                                    'text-[10px]',
                                    delta >= 0 ? 'text-fern' : 'text-clay'
                                  )}
                                >
                                  Δ {delta >= 0 ? `+${delta}` : delta}
                                </div>
                              )}
                            </td>
                          )
                        })}
                        <td className="p-2 text-center">
                          <Button
                            size="icon"
                            variant={inChat ? 'default' : 'ghost'}
                            className={cn('h-7 w-7', inChat && 'bg-teal text-primary-foreground hover:bg-teal-deep')}
                            title={t('research.toggleChatContext')}
                            onClick={() =>
                              onExperimentContextChange(run.id, inChat ? 'off' : 'full')
                            }
                          >
                            <MessageSquarePlus className="h-3.5 w-3.5" />
                          </Button>
                        </td>
                        <td className="p-2 text-end whitespace-nowrap">
                          <Button
                            size="icon"
                            variant="ghost"
                            className="h-7 w-7"
                            onClick={() => {
                              setEditingRun(run)
                              setRunDialogOpen(true)
                            }}
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            size="icon"
                            variant="ghost"
                            className="h-7 w-7"
                            onClick={() => void cloneRun.mutateAsync(run.id)}
                          >
                            <Copy className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            size="icon"
                            variant="ghost"
                            className="h-7 w-7 text-destructive hover:text-destructive"
                            onClick={() => void deleteRun.mutateAsync(run.id)}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog open={groupDialogOpen} onOpenChange={setGroupDialogOpen}>
        <DialogContent className="sm:max-w-[460px]">
          <DialogHeader>
            <DialogTitle>{t('research.newGroup')}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1">
              <Label htmlFor="group-name">{t('research.groupName')}</Label>
              <Input
                id="group-name"
                value={groupName}
                onChange={(e) => setGroupName(e.target.value)}
                placeholder="Main Results on GSM8K"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="group-desc">{t('research.descriptionLabel')}</Label>
              <Input
                id="group-desc"
                value={groupDesc}
                onChange={(e) => setGroupDesc(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="group-metrics">{t('research.primaryMetricsHint')}</Label>
              <Input
                id="group-metrics"
                value={groupMetricsText}
                onChange={(e) => setGroupMetricsText(e.target.value)}
                className="font-mono text-xs"
                placeholder="Acc, F1, Loss"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="group-ablation">{t('research.ablationFactorsHint')}</Label>
              <Input
                id="group-ablation"
                value={groupAblationText}
                onChange={(e) => setGroupAblationText(e.target.value)}
                placeholder="Module A, Auxiliary Loss"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setGroupDialogOpen(false)}>
              {t('common.cancel')}
            </Button>
            <Button
              onClick={() => void handleCreateGroup()}
              disabled={createGroup.isPending || !groupName.trim()}
            >
              {t('common.save')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {activeGroup && (
        <>
          <ExperimentRunDialog
            open={runDialogOpen}
            onOpenChange={setRunDialogOpen}
            notebookId={notebookId}
            group={activeGroup}
            sources={sources}
            initialRun={editingRun}
          />
          <ExperimentExportDialog
            open={exportOpen}
            onOpenChange={setExportOpen}
            runIds={targetRunIds}
            groupId={activeGroup.id}
            defaultCaption={activeGroup.name}
          />
          <ExperimentIngestDialog
            open={ingestOpen}
            onOpenChange={setIngestOpen}
            notebookId={notebookId}
            groupId={activeGroup.id}
          />
          <ExtractBaselineDialog
            open={extractOpen}
            onOpenChange={setExtractOpen}
            notebookId={notebookId}
            groupId={activeGroup.id}
            sources={sources}
          />
          <DraftAnalysisDialog
            open={draftOpen}
            onOpenChange={setDraftOpen}
            notebookId={notebookId}
            groupId={activeGroup.id}
            runIds={targetRunIds}
          />
        </>
      )}
    </div>
  )
}
