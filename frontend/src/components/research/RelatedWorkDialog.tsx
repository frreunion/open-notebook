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
import { Input } from '@/components/ui/input'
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
import { matrixApi } from '@/lib/api/matrix'
import { useTranslation } from '@/lib/hooks/use-translation'

interface RelatedWorkDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  matrixId: string
  sourceIds: string[]
}

export function RelatedWorkDialog({
  open,
  onOpenChange,
  matrixId,
  sourceIds,
}: RelatedWorkDialogProps) {
  const { t, language } = useTranslation()
  const queryClient = useQueryClient()
  const [topic, setTopic] = useState('')
  const [differences, setDifferences] = useState('')
  const [draftLang, setDraftLang] = useState(language.startsWith('zh') ? 'zh' : 'en')
  const [draft, setDraft] = useState('')
  const [bibtex, setBibtex] = useState('')
  const [busy, setBusy] = useState(false)

  const handleGenerate = async (saveAsNote: boolean) => {
    if (!topic.trim() || !differences.trim()) return
    setBusy(true)
    try {
      const res = await matrixApi.draftRelatedWork(matrixId, {
        research_topic: topic.trim(),
        key_differences: differences.trim(),
        source_ids: sourceIds.length > 0 ? sourceIds : undefined,
        language: draftLang,
        save_as_note: saveAsNote,
      })
      setDraft(res.draft)
      setBibtex(res.bibtex)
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

  const handleCopy = async (text: string) => {
    await navigator.clipboard.writeText(text)
    toast.success(t('research.copied'))
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[720px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{t('research.relatedWorkTitle')}</DialogTitle>
          <DialogDescription>{t('research.relatedWorkDesc')}</DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-2 space-y-1">
              <Label htmlFor="rw-topic">{t('research.researchTopicLabel')}</Label>
              <Input
                id="rw-topic"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Parameter-efficient fine-tuning for multimodal LLMs"
              />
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

          <div className="space-y-1">
            <Label htmlFor="rw-diff">{t('research.keyDifferencesLabel')}</Label>
            <Textarea
              id="rw-diff"
              value={differences}
              onChange={(e) => setDifferences(e.target.value)}
              rows={2}
              placeholder="Unlike prior methods, our approach reduces VRAM by 40% without sacrificing accuracy..."
            />
          </div>

          <Textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={9}
            placeholder={t('research.draftPlaceholder')}
          />

          {bibtex && (
            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <Label>{t('research.tabBibtex')}</Label>
                <Button variant="ghost" size="sm" onClick={() => void handleCopy(bibtex)}>
                  <Copy className="h-3.5 w-3.5 me-1" />
                  {t('research.copy')}
                </Button>
              </div>
              <Textarea readOnly value={bibtex} rows={5} className="font-mono text-xs" />
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => void handleCopy(draft)} disabled={!draft}>
            <Copy className="h-4 w-4 me-2" />
            {t('research.copy')}
          </Button>
          <Button
            variant="outline"
            onClick={() => void handleGenerate(true)}
            disabled={busy || !topic.trim() || !differences.trim()}
          >
            <Save className="h-4 w-4 me-2" />
            {t('research.generateAndSaveNote')}
          </Button>
          <Button
            onClick={() => void handleGenerate(false)}
            disabled={busy || !topic.trim() || !differences.trim()}
          >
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
