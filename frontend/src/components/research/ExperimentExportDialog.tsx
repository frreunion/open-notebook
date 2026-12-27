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
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Checkbox } from '@/components/ui/checkbox'
import { Copy, Download, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { experimentsApi } from '@/lib/api/experiments'
import { useTranslation } from '@/lib/hooks/use-translation'

interface ExperimentExportDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  runIds: string[]
  groupId?: string
  defaultCaption?: string
}

export function ExperimentExportDialog({
  open,
  onOpenChange,
  runIds,
  groupId,
  defaultCaption,
}: ExperimentExportDialogProps) {
  const { t } = useTranslation()
  const [format, setFormat] = useState<'latex' | 'markdown' | 'csv'>('latex')
  const [highlightBest, setHighlightBest] = useState(true)
  const [includeAblation, setIncludeAblation] = useState(true)
  const [includeCompute, setIncludeCompute] = useState(false)
  const [twoColumn, setTwoColumn] = useState(false)
  const [caption, setCaption] = useState(defaultCaption ?? '')
  const [label, setLabel] = useState('tab:experiment-results')
  const [content, setContent] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (defaultCaption) setCaption(defaultCaption)
  }, [defaultCaption])

  useEffect(() => {
    if (!open || runIds.length === 0) return
    let active = true
    setLoading(true)
    experimentsApi
      .exportExperiments({
        run_ids: runIds,
        group_id: groupId,
        format,
        include_ablation: includeAblation,
        include_compute: includeCompute,
        highlight_best: highlightBest,
        two_column: twoColumn,
        caption: caption.trim() || undefined,
        label: label.trim() || undefined,
      })
      .then((res) => {
        if (active) setContent(res.content)
      })
      .catch(() => {
        if (active) toast.error(t('research.actionFailed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [open, runIds, groupId, format, includeAblation, includeCompute, highlightBest, twoColumn, caption, label, t])

  const handleCopy = async () => {
    await navigator.clipboard.writeText(content)
    toast.success(t('research.copied'))
  }

  const handleDownload = () => {
    const ext = format === 'latex' ? 'tex' : format === 'markdown' ? 'md' : 'csv'
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `experiments.${ext}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[720px]">
        <DialogHeader>
          <DialogTitle>{t('research.exportExperimentsTitle')}</DialogTitle>
          <DialogDescription>
            {t('research.selectedRunsCount', { count: runIds.length })}
          </DialogDescription>
        </DialogHeader>

        <Tabs value={format} onValueChange={(v) => setFormat(v as 'latex' | 'markdown' | 'csv')}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="latex">{t('research.formatLatex')}</TabsTrigger>
            <TabsTrigger value="markdown">{t('research.formatMarkdown')}</TabsTrigger>
            <TabsTrigger value="csv">{t('research.formatCsv')}</TabsTrigger>
          </TabsList>
        </Tabs>

        <div className="flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2 cursor-pointer">
            <Checkbox checked={includeAblation} onCheckedChange={(c) => setIncludeAblation(c === true)} />
            <span>{t('research.includeAblation')}</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <Checkbox checked={includeCompute} onCheckedChange={(c) => setIncludeCompute(c === true)} />
            <span>{t('research.includeCompute')}</span>
          </label>
          {format === 'latex' && (
            <>
              <label className="flex items-center gap-2 cursor-pointer">
                <Checkbox checked={highlightBest} onCheckedChange={(c) => setHighlightBest(c === true)} />
                <span>{t('research.highlightBest')}</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <Checkbox checked={twoColumn} onCheckedChange={(c) => setTwoColumn(c === true)} />
                <span>{t('research.twoColumnTable')}</span>
              </label>
            </>
          )}
        </div>

        {format === 'latex' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="space-y-1">
              <Label htmlFor="tex-caption">{t('research.captionLabel')}</Label>
              <Input id="tex-caption" value={caption} onChange={(e) => setCaption(e.target.value)} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="tex-label">{t('research.tableLabel')}</Label>
              <Input id="tex-label" value={label} onChange={(e) => setLabel(e.target.value)} className="font-mono text-xs" />
            </div>
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-5 w-5 animate-spin text-teal" />
          </div>
        ) : (
          <Textarea readOnly value={content} rows={12} className="font-mono text-xs" />
        )}

        <DialogFooter>
          <Button variant="outline" onClick={() => void handleCopy()} disabled={!content}>
            <Copy className="h-4 w-4 me-2" />
            {t('research.copy')}
          </Button>
          <Button onClick={handleDownload} disabled={!content}>
            <Download className="h-4 w-4 me-2" />
            {t('research.download')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
