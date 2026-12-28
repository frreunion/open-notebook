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
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Copy, Loader2, Save, Sparkles } from 'lucide-react'
import { toast } from 'sonner'
import { experimentsApi } from '@/lib/api/experiments'
import { useTranslation } from '@/lib/hooks/use-translation'

interface DraftAnalysisDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
  groupId?: string
  runIds: string[]
}

export function DraftAnalysisDialog({
  open,
  onOpenChange,
  notebookId,
  groupId,
  runIds,
}: DraftAnalysisDialogProps) {
  const { t, language } = useTranslation()
  const queryClient = useQueryClient()
  const [sectionType, setSectionType] = useState<'setup' | 'main_results' | 'ablation'>('main_results')
  const [draftLang, setDraftLang] = useState(language.startsWith('zh') ? 'zh' : 'en')
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)

  const handleGenerate = async (saveAsNote: boolean) => {
    if (runIds.length === 0) return
    setBusy(true)
    try {
      const res = await experimentsApi.draftAnalysis({
        run_ids: runIds,
        group_id: groupId,
        notebook_id: notebookId,
        section_type: sectionType,
        language: draftLang,
        save_as_note: saveAsNote,
      })
      setDraft(res.draft)
      if (saveAsNote) {
        queryClient.invalidateQueries({ queryKey: ['notes'] })
        toast.success(t('research.savedAsNote'))
      }
    } catch {
      toast.error(t('research.actionFailed'))
    } finally {
      setBusy(false)
    }
  }

  const handleCopy = async () => {
    await navigator.clipboard.writeText(draft)
    toast.success(t('research.copied'))
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[700px]">
        <DialogHeader>
          <DialogTitle>{t('research.draftAnalysisTitle')}</DialogTitle>
          <DialogDescription>
            {t('research.selectedRunsCount', { count: runIds.length })}
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1">
            <Label>{t('research.sectionTypeLabel')}</Label>
            <Select value={sectionType} onValueChange={(v) => setSectionType(v as 'setup' | 'main_results' | 'ablation')}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="setup">{t('research.sectionSetup')}</SelectItem>
                <SelectItem value="main_results">{t('research.sectionMainResults')}</SelectItem>
                <SelectItem value="ablation">{t('research.sectionAblation')}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1">
            <Label>{t('research.outputLanguageLabel')}</Label>
            <Select value={draftLang} onValueChange={setDraftLang}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="en">English</SelectItem>
                <SelectItem value="zh">中文</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <Textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          rows={12}
          placeholder={t('research.draftPlaceholder')}
        />

        <DialogFooter>
          <Button variant="outline" onClick={() => void handleCopy()} disabled={!draft}>
            <Copy className="h-4 w-4 me-2" />
            {t('research.copy')}
          </Button>
          <Button
            variant="outline"
            onClick={() => void handleGenerate(true)}
            disabled={busy || runIds.length === 0}
          >
            <Save className="h-4 w-4 me-2" />
            {t('research.generateAndSaveNote')}
          </Button>
          <Button onClick={() => void handleGenerate(false)} disabled={busy || runIds.length === 0}>
            {busy ? (
              <Loader2 className="h-4 w-4 me-2 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4 me-2" />
            )}
            {t('research.generateDraft')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
