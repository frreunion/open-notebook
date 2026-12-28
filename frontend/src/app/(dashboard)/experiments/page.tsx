'use client'

import { useMemo, useState } from 'react'
import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { ExternalLink, FileCode2, FlaskConical } from 'lucide-react'
import { LoadingSpinner } from '@/components/common/LoadingSpinner'
import { useNotebooks } from '@/lib/hooks/use-notebooks'
import { useExperimentRuns } from '@/lib/hooks/use-experiments'
import { useTranslation } from '@/lib/hooks/use-translation'
import { ExperimentExportDialog } from '@/components/research/ExperimentExportDialog'
import type { ExperimentRunStatus, ExperimentRunType } from '@/lib/types/research'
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

export default function ExperimentsOverviewPage() {
  const { t } = useTranslation()
  const [notebookFilter, setNotebookFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [query, setQuery] = useState('')
  const [exportOpen, setExportOpen] = useState(false)

  const { data: notebooks = [] } = useNotebooks()
  const notebookNames = useMemo(() => {
    const map = new Map<string, string>()
    for (const nb of notebooks) {
      map.set(nb.id, nb.name)
    }
    return map
  }, [notebooks])

  const { data: runs = [], isLoading } = useExperimentRuns({
    notebook_id: notebookFilter !== 'all' ? notebookFilter : undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
    run_type: typeFilter !== 'all' ? typeFilter : undefined,
  })

  const filteredRuns = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return runs
    return runs.filter(
      (r) =>
        r.name.toLowerCase().includes(q) ||
        (r.model_name ?? '').toLowerCase().includes(q) ||
        (r.dataset ?? '').toLowerCase().includes(q)
    )
  }, [runs, query])

  const metricKeys = useMemo(() => {
    const keys: string[] = []
    for (const run of filteredRuns) {
      for (const k of Object.keys(run.metrics ?? {})) {
        if (!keys.includes(k)) keys.push(k)
      }
      for (const k of Object.keys(run.reported_metrics ?? {})) {
        if (!keys.includes(k)) keys.push(k)
      }
    }
    return keys.slice(0, 6)
  }, [filteredRuns])

  return (
    <AppShell>
      <div className="p-6 space-y-4 flex-1 min-h-0 flex flex-col">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-fern" />
              <h1 className="font-display text-2xl font-bold tracking-tight">
                {t('research.globalExperimentsTitle')}
              </h1>
            </div>
            <p className="text-sm text-muted-foreground">
              {t('research.globalExperimentsDesc')}
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            disabled={filteredRuns.length === 0}
            onClick={() => setExportOpen(true)}
          >
            <FileCode2 className="h-4 w-4 me-2" />
            {t('research.exportLatex')}
          </Button>
        </div>

        <Card className="flex-1 min-h-0 flex flex-col">
          <CardHeader className="pb-3">
            <div className="flex flex-wrap items-center gap-2">
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t('common.search')}
                className="w-60 h-8 text-xs"
              />
              <Select value={notebookFilter} onValueChange={setNotebookFilter}>
                <SelectTrigger className="w-48 h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{t('research.allNotebooks')}</SelectItem>
                  {notebooks.map((nb) => (
                    <SelectItem key={nb.id} value={nb.id}>
                      {nb.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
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
              <CardTitle className="ms-auto text-xs font-mono text-muted-foreground">
                {filteredRuns.length}
              </CardTitle>
            </div>
          </CardHeader>

          <CardContent className="flex-1 overflow-auto">
            {isLoading ? (
              <div className="flex justify-center py-12">
                <LoadingSpinner size="md" />
              </div>
            ) : filteredRuns.length === 0 ? (
              <div className="text-center py-12 text-sm text-muted-foreground">
                {t('research.noRunsYet')}
              </div>
            ) : (
              <div className="overflow-x-auto border border-border rounded-md">
                <table className="w-full text-xs border-collapse">
                  <thead className="bg-muted/50 border-b border-border">
                    <tr>
                      <th className="p-2 text-start font-medium">{t('research.runName')}</th>
                      <th className="p-2 text-start font-medium">{t('common.notebook')}</th>
                      <th className="p-2 text-start font-medium">{t('research.statusLabel')}</th>
                      <th className="p-2 text-start font-medium">{t('research.modelName')}</th>
                      <th className="p-2 text-start font-medium">{t('research.dataset')}</th>
                      {metricKeys.map((k) => (
                        <th key={k} className="p-2 text-end font-mono font-medium whitespace-nowrap">
                          {k}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {filteredRuns.map((run) => (
                      <tr key={run.id} className="hover:bg-muted/30">
                        <td className="p-2">
                          <div className="font-medium text-foreground">{run.name}</div>
                          <div className="text-[11px] text-muted-foreground flex items-center gap-1.5">
                            <span>{t(TYPE_LABELS[run.run_type])}</span>
                            {run.is_paper_reported && (
                              <Badge variant="outline" className="text-[10px] py-0 px-1">
                                {t('research.paperBadge')}
                              </Badge>
                            )}
                          </div>
                        </td>
                        <td className="p-2 whitespace-nowrap">
                          <Link
                            href={`/notebooks/${encodeURIComponent(run.notebook)}`}
                            className="inline-flex items-center gap-1 text-teal hover:underline"
                          >
                            <span>{notebookNames.get(run.notebook) || run.notebook}</span>
                            <ExternalLink className="h-3 w-3" />
                          </Link>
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
                        {metricKeys.map((k) => {
                          const val =
                            run.metrics?.[k] ??
                            (run.is_paper_reported ? run.reported_metrics?.[k] : undefined)
                          return (
                            <td key={k} className="p-2 text-end font-mono whitespace-nowrap">
                              {val !== undefined && val !== null ? String(val) : '--'}
                            </td>
                          )
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        <ExperimentExportDialog
          open={exportOpen}
          onOpenChange={setExportOpen}
          runIds={filteredRuns.map((r) => r.id)}
        />
      </div>
    </AppShell>
  )
}
