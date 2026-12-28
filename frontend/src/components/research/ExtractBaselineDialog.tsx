'use client'

import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Loader2, Sparkles } from 'lucide-react'
import { toast } from 'sonner'
import { experimentsApi } from '@/lib/api/experiments'
import { useTranslation } from '@/lib/hooks/use-translation'
import type { ExtractedBaseline } from '@/lib/types/research'
import type { SourceListResponse } from '@/lib/types/api'

interface ExtractBaselineDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
  groupId: string
  sources: SourceListResponse[]
}

export function ExtractBaselineDialog({
  open,
  onOpenChange,
  notebookId,
  groupId,
  sources,
}: ExtractBaselineDialogProps) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [sourceId, setSourceId] = useState('')
  const [busy, setBusy] = useState(false)
  const [preview, setPreview] = useState<ExtractedBaseline | null>(null)

  const handleExtract = async (createRecords: boolean) => {
    if (!sourceId) return
    setBusy(true)
    try {
      const res = await experimentsApi.extractFromSource({
        source_id: sourceId,
        group_id: groupId,
        notebook_id: notebookId,
        create_records: createRecords,
      })
      setPreview(res.extracted)
      if (createRecords) {
        queryClient.invalidateQueries({ queryKey: ['experiments', 'runs'] })
        toast.success(t('research.baselineCreated'))
        onOpenChange(false)
        setPreview(null)
      }
    } catch {
      toast.error(t('research.actionFailed'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[640px] max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{t('research.extractBaselineTitle')}</DialogTitle>
          <DialogDescription>{t('research.extractBaselineDesc')}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label>{t('research.selectPaperLabel')}</Label>
            <Select value={sourceId} onValueChange={setSourceId}>
              <SelectTrigger>
                <SelectValue placeholder={t('research.selectPaperPlaceholder')} />
              </SelectTrigger>
              <SelectContent>
                {sources.map((src) => (
                  <SelectItem key={src.id} value={src.id}>
                    {src.title || src.id}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {preview && (
            <div className="border border-border rounded-md bg-muted/30 p-3 space-y-2 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <span className="text-muted-foreground">{t('research.modelName')}: </span>
                  <span className="font-mono">{preview.model_name || '--'}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">{t('research.dataset')}: </span>
                  <span className="font-mono">{preview.dataset || '--'}</span>
                </div>
                <div className="col-span-2">
                  <span className="text-muted-foreground">{t('research.hardware')}: </span>
                  <span className="font-mono">{preview.hardware || '--'}</span>
                </div>
              </div>
              <div>
                <div className="text-muted-foreground mb-1">{t('research.reportedMetricsLabel')}</div>
                <pre className="font-mono bg-card border border-border rounded p-2 overflow-x-auto">
                  {JSON.stringify(preview.reported_metrics, null, 2)}
                </pre>
              </div>
              <div>
                <div className="text-muted-foreground mb-1">{t('research.hyperparamsLabel')}</div>
                <pre className="font-mono bg-card border border-border rounded p-2 overflow-x-auto">
                  {JSON.stringify(preview.hyperparams, null, 2)}
                </pre>
              </div>
              {preview.notes && <p className="text-foreground whitespace-pre-wrap">{preview.notes}</p>}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="outline"
            onClick={() => void handleExtract(false)}
            disabled={busy || !sourceId}
          >
            {busy && <Loader2 className="h-4 w-4 me-2 animate-spin" />}
            {t('research.previewExtract')}
          </Button>
          <Button onClick={() => void handleExtract(true)} disabled={busy || !sourceId}>
            {busy ? (
              <Loader2 className="h-4 w-4 me-2 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4 me-2" />
            )}
            {t('research.createBaselineAndRepro')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
