'use client'

import { useEffect, useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Loader2, Plus, Trash2 } from 'lucide-react'
import { useCreateExperimentRun, useUpdateExperimentRun } from '@/lib/hooks/use-experiments'
import { useTranslation } from '@/lib/hooks/use-translation'
import type {
  ExperimentGroupResponse,
  ExperimentRunResponse,
  ExperimentRunStatus,
  ExperimentRunType,
} from '@/lib/types/research'
import type { SourceListResponse } from '@/lib/types/api'

interface KVRow {
  key: string
  value: string
}

function recordToRows(rec?: Record<string, unknown>): KVRow[] {
  if (!rec) return []
  return Object.entries(rec).map(([key, value]) => ({
    key,
    value: value === null || value === undefined ? '' : String(value),
  }))
}

function rowsToRecord(rows: KVRow[]): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const row of rows) {
    const k = row.key.trim()
    if (!k) continue
    const raw = row.value.trim()
    if (raw === '') continue
    const num = Number(raw)
    if (!Number.isNaN(num) && /^-?\d+(\.\d+)?(e[+-]?\d+)?$/i.test(raw)) {
      out[k] = num
    } else if (raw.toLowerCase() === 'true' || raw.toLowerCase() === 'false') {
      out[k] = raw.toLowerCase() === 'true'
    } else {
      out[k] = raw
    }
  }
  return out
}

function KVEditor({
  label,
  rows,
  onChange,
  keyPlaceholder,
  valuePlaceholder,
  addLabel,
}: {
  label: string
  rows: KVRow[]
  onChange: (rows: KVRow[]) => void
  keyPlaceholder: string
  valuePlaceholder: string
  addLabel: string
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <Label>{label}</Label>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => onChange([...rows, { key: '', value: '' }])}
        >
          <Plus className="h-3.5 w-3.5 me-1" />
          {addLabel}
        </Button>
      </div>
      <div className="space-y-1.5">
        {rows.map((row, idx) => (
          <div key={idx} className="flex items-center gap-2">
            <Input
              value={row.key}
              placeholder={keyPlaceholder}
              className="font-mono text-xs flex-1"
              onChange={(e) => {
                const next = [...rows]
                next[idx] = { ...next[idx], key: e.target.value }
                onChange(next)
              }}
            />
            <Input
              value={row.value}
              placeholder={valuePlaceholder}
              className="font-mono text-xs flex-1"
              onChange={(e) => {
                const next = [...rows]
                next[idx] = { ...next[idx], value: e.target.value }
                onChange(next)
              }}
            />
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => onChange(rows.filter((_, i) => i !== idx))}
              className="text-destructive hover:text-destructive shrink-0"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </Button>
          </div>
        ))}
      </div>
    </div>
  )
}

interface ExperimentRunDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
  group: ExperimentGroupResponse
  sources: SourceListResponse[]
  initialRun?: ExperimentRunResponse | null
}

export function ExperimentRunDialog({
  open,
  onOpenChange,
  notebookId,
  group,
  sources,
  initialRun,
}: ExperimentRunDialogProps) {
  const { t } = useTranslation()
  const createRun = useCreateExperimentRun()
  const updateRun = useUpdateExperimentRun()
  const busy = createRun.isPending || updateRun.isPending

  const [name, setName] = useState('')
  const [runType, setRunType] = useState<ExperimentRunType>('proposed')
  const [status, setStatus] = useState<ExperimentRunStatus>('planned')
  const [isPaperReported, setIsPaperReported] = useState(false)
  const [modelName, setModelName] = useState('')
  const [dataset, setDataset] = useState('')
  const [seed, setSeed] = useState('')
  const [hardware, setHardware] = useState('')
  const [repoUrl, setRepoUrl] = useState('')
  const [gitCommit, setGitCommit] = useState('')
  const [runCommand, setRunCommand] = useState('')
  const [hypothesis, setHypothesis] = useState('')
  const [notes, setNotes] = useState('')
  const [hyperparamsRows, setHyperparamsRows] = useState<KVRow[]>([])
  const [metricsRows, setMetricsRows] = useState<KVRow[]>([])
  const [reportedRows, setReportedRows] = useState<KVRow[]>([])
  const [computeRows, setComputeRows] = useState<KVRow[]>([])
  const [ablationFlags, setAblationFlags] = useState<Record<string, boolean>>({})
  const [sourceRefs, setSourceRefs] = useState<string[]>([])

  useEffect(() => {
    if (!open) return
    if (initialRun) {
      setName(initialRun.name)
      setRunType(initialRun.run_type)
      setStatus(initialRun.status)
      setIsPaperReported(initialRun.is_paper_reported)
      setModelName(initialRun.model_name ?? '')
      setDataset(initialRun.dataset ?? '')
      setSeed(initialRun.seed !== null && initialRun.seed !== undefined ? String(initialRun.seed) : '')
      setHardware(initialRun.hardware ?? '')
      setRepoUrl(initialRun.repo_url ?? '')
      setGitCommit(initialRun.git_commit ?? '')
      setRunCommand(initialRun.run_command ?? '')
      setHypothesis(initialRun.hypothesis ?? '')
      setNotes(initialRun.notes ?? '')
      setHyperparamsRows(recordToRows(initialRun.hyperparams))
      setMetricsRows(recordToRows(initialRun.metrics))
      setReportedRows(recordToRows(initialRun.reported_metrics))
      setComputeRows(recordToRows(initialRun.compute_cost))
      setAblationFlags({ ...(initialRun.ablation_flags ?? {}) })
      setSourceRefs([...(initialRun.source_refs ?? [])])
    } else {
      setName('')
      setRunType('proposed')
      setStatus('planned')
      setIsPaperReported(false)
      setModelName('')
      setDataset('')
      setSeed('42')
      setHardware('')
      setRepoUrl('')
      setGitCommit('')
      setRunCommand('')
      setHypothesis('')
      setNotes('')
      setHyperparamsRows([
        { key: 'lr', value: '1e-4' },
        { key: 'batch_size', value: '32' },
      ])
      setMetricsRows(
        (group.primary_metrics ?? []).map((m) => ({ key: m.name, value: '' }))
      )
      setReportedRows([])
      setComputeRows([])
      setAblationFlags({})
      setSourceRefs([])
    }
  }, [open, initialRun, group])

  const handleSave = async () => {
    if (!name.trim()) return
    const payload = {
      name: name.trim(),
      run_type: runType,
      status,
      is_paper_reported: isPaperReported,
      model_name: modelName.trim() || null,
      dataset: dataset.trim() || null,
      seed: seed.trim() ? Number.parseInt(seed.trim(), 10) : null,
      hardware: hardware.trim() || null,
      repo_url: repoUrl.trim() || null,
      git_commit: gitCommit.trim() || null,
      run_command: runCommand.trim() || null,
      hypothesis: hypothesis.trim() || null,
      notes: notes.trim() || null,
      hyperparams: rowsToRecord(hyperparamsRows),
      metrics: rowsToRecord(metricsRows),
      reported_metrics: rowsToRecord(reportedRows),
      compute_cost: rowsToRecord(computeRows),
      ablation_flags: ablationFlags,
      source_refs: sourceRefs,
    }
    if (initialRun) {
      await updateRun.mutateAsync({ runId: initialRun.id, data: payload })
    } else {
      await createRun.mutateAsync({
        group_id: group.id,
        notebook_id: notebookId,
        ...payload,
      })
    }
    onOpenChange(false)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[740px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {initialRun ? t('research.editRun') : t('research.newRun')}
          </DialogTitle>
          <DialogDescription>{group.name}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-2 space-y-1.5">
              <Label htmlFor="run-name">{t('research.runName')}</Label>
              <Input
                id="run-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Ours + ModuleA (seed 42)"
              />
            </div>
            <div className="space-y-1.5">
              <Label>{t('research.runType')}</Label>
              <Select value={runType} onValueChange={(v) => setRunType(v as ExperimentRunType)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="reproduction">{t('research.typeReproduction')}</SelectItem>
                  <SelectItem value="baseline">{t('research.typeBaseline')}</SelectItem>
                  <SelectItem value="ablation">{t('research.typeAblation')}</SelectItem>
                  <SelectItem value="proposed">{t('research.typeProposed')}</SelectItem>
                  <SelectItem value="hpo">{t('research.typeHpo')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
            <div className="space-y-1.5">
              <Label>{t('research.statusLabel')}</Label>
              <Select value={status} onValueChange={(v) => setStatus(v as ExperimentRunStatus)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="planned">{t('research.statusPlanned')}</SelectItem>
                  <SelectItem value="running">{t('research.statusRunning')}</SelectItem>
                  <SelectItem value="matched">{t('research.statusMatched')}</SelectItem>
                  <SelectItem value="completed">{t('research.statusCompleted')}</SelectItem>
                  <SelectItem value="failed">{t('research.statusFailed')}</SelectItem>
                  <SelectItem value="discarded">{t('research.statusDiscarded')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="run-seed">{t('research.seed')}</Label>
              <Input
                id="run-seed"
                type="number"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
                className="font-mono"
              />
            </div>
            <label className="flex items-center gap-2 pb-2 text-sm cursor-pointer">
              <Checkbox
                checked={isPaperReported}
                onCheckedChange={(checked) => setIsPaperReported(checked === true)}
              />
              <span>{t('research.paperReportedFlag')}</span>
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="run-model">{t('research.modelName')}</Label>
              <Input id="run-model" value={modelName} onChange={(e) => setModelName(e.target.value)} placeholder="Qwen2.5-7B" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="run-dataset">{t('research.dataset')}</Label>
              <Input id="run-dataset" value={dataset} onChange={(e) => setDataset(e.target.value)} placeholder="GSM8K test" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="run-hardware">{t('research.hardware')}</Label>
              <Input id="run-hardware" value={hardware} onChange={(e) => setHardware(e.target.value)} placeholder="4x A100-80G" />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="run-repo">{t('research.repoUrl')}</Label>
              <Input id="run-repo" value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} placeholder="https://github.com/..." className="font-mono text-xs" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="run-commit">{t('research.gitCommit')}</Label>
              <Input id="run-commit" value={gitCommit} onChange={(e) => setGitCommit(e.target.value)} placeholder="a1b2c3d" className="font-mono text-xs" />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="run-cmd">{t('research.runCommand')}</Label>
            <Input id="run-cmd" value={runCommand} onChange={(e) => setRunCommand(e.target.value)} className="font-mono text-xs" placeholder="torchrun --nproc_per_node=4 train.py" />
          </div>

          {group.ablation_factors && group.ablation_factors.length > 0 && (
            <div className="space-y-2">
              <Label>{t('research.ablationFactors')}</Label>
              <div className="flex flex-wrap gap-3">
                {group.ablation_factors.map((factor) => (
                  <label key={factor} className="flex items-center gap-2 text-sm cursor-pointer">
                    <Checkbox
                      checked={Boolean(ablationFlags[factor])}
                      onCheckedChange={(checked) =>
                        setAblationFlags((prev) => ({ ...prev, [factor]: checked === true }))
                      }
                    />
                    <span>{factor}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <KVEditor
              label={t('research.metricsLabel')}
              rows={metricsRows}
              onChange={setMetricsRows}
              keyPlaceholder="Top-1"
              valuePlaceholder="83.4"
              addLabel={t('common.add')}
            />
            <KVEditor
              label={t('research.reportedMetricsLabel')}
              rows={reportedRows}
              onChange={setReportedRows}
              keyPlaceholder="Top-1"
              valuePlaceholder="83.1"
              addLabel={t('common.add')}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <KVEditor
              label={t('research.hyperparamsLabel')}
              rows={hyperparamsRows}
              onChange={setHyperparamsRows}
              keyPlaceholder="lr"
              valuePlaceholder="3e-4"
              addLabel={t('common.add')}
            />
            <KVEditor
              label={t('research.computeCostLabel')}
              rows={computeRows}
              onChange={setComputeRows}
              keyPlaceholder="gpu_hours"
              valuePlaceholder="12.5"
              addLabel={t('common.add')}
            />
          </div>

          {sources.length > 0 && (
            <div className="space-y-2">
              <Label>{t('research.linkedPapers')}</Label>
              <div className="max-h-28 overflow-y-auto border border-border rounded-md p-2 space-y-1.5">
                {sources.map((src) => (
                  <label key={src.id} className="flex items-center gap-2 text-xs cursor-pointer">
                    <Checkbox
                      checked={sourceRefs.includes(src.id)}
                      onCheckedChange={(checked) =>
                        setSourceRefs((prev) =>
                          checked === true
                            ? [...prev, src.id]
                            : prev.filter((id) => id !== src.id)
                        )
                      }
                    />
                    <span className="truncate">{src.title || src.id}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-1.5">
            <Label htmlFor="run-hypothesis">{t('research.hypothesis')}</Label>
            <Textarea id="run-hypothesis" value={hypothesis} onChange={(e) => setHypothesis(e.target.value)} rows={2} />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="run-notes">{t('research.notesLabel')}</Label>
            <Textarea id="run-notes" value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
            {t('common.cancel')}
          </Button>
          <Button onClick={() => void handleSave()} disabled={busy || !name.trim()}>
            {busy && <Loader2 className="h-4 w-4 me-2 animate-spin" />}
            {t('common.save')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
