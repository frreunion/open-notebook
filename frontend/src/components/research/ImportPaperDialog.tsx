'use client'

import { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Checkbox } from '@/components/ui/checkbox'
import { Loader2 } from 'lucide-react'
import { useImportArxiv, useImportBibtex, useImportDoi } from '@/lib/hooks/use-papers'
import { useTranslation } from '@/lib/hooks/use-translation'

interface ImportPaperDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
  onImported?: () => void
}

export function ImportPaperDialog({
  open,
  onOpenChange,
  notebookId,
  onImported,
}: ImportPaperDialogProps) {
  const { t } = useTranslation()
  const [tab, setTab] = useState<'arxiv' | 'doi' | 'bibtex'>('arxiv')
  const [arxivId, setArxivId] = useState('')
  const [doi, setDoi] = useState('')
  const [bibtex, setBibtex] = useState('')
  const [downloadPdf, setDownloadPdf] = useState(true)
  const [tagsText, setTagsText] = useState('')

  const importArxiv = useImportArxiv(notebookId)
  const importDoi = useImportDoi(notebookId)
  const importBibtex = useImportBibtex(notebookId)

  const busy = importArxiv.isPending || importDoi.isPending || importBibtex.isPending

  const parseTags = () =>
    tagsText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

  const resetAndClose = () => {
    setArxivId('')
    setDoi('')
    setBibtex('')
    setTagsText('')
    onOpenChange(false)
    onImported?.()
  }

  const handleSubmit = async () => {
    const paper_tags = parseTags()
    if (tab === 'arxiv' && arxivId.trim()) {
      await importArxiv.mutateAsync({ identifier: arxivId.trim(), download_pdf: downloadPdf, paper_tags })
      resetAndClose()
    } else if (tab === 'doi' && doi.trim()) {
      await importDoi.mutateAsync({ identifier: doi.trim(), download_pdf: downloadPdf, paper_tags })
      resetAndClose()
    } else if (tab === 'bibtex' && bibtex.trim()) {
      await importBibtex.mutateAsync({ bibtex_content: bibtex.trim(), paper_tags })
      resetAndClose()
    }
  }

  const handleBibFile = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    const text = await file.text()
    setBibtex(text)
  }

  const canSubmit =
    !busy &&
    ((tab === 'arxiv' && arxivId.trim().length > 0) ||
      (tab === 'doi' && doi.trim().length > 0) ||
      (tab === 'bibtex' && bibtex.trim().length > 0))

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[560px]">
        <DialogHeader>
          <DialogTitle>{t('research.importPaperTitle')}</DialogTitle>
          <DialogDescription>{t('research.importPaperDesc')}</DialogDescription>
        </DialogHeader>

        <Tabs value={tab} onValueChange={(v) => setTab(v as 'arxiv' | 'doi' | 'bibtex')}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="arxiv">{t('research.tabArxiv')}</TabsTrigger>
            <TabsTrigger value="doi">{t('research.tabDoi')}</TabsTrigger>
            <TabsTrigger value="bibtex">{t('research.tabBibtex')}</TabsTrigger>
          </TabsList>

          <TabsContent value="arxiv" className="space-y-4 pt-3">
            <div className="space-y-2">
              <Label htmlFor="arxiv-id">{t('research.arxivIdLabel')}</Label>
              <Input
                id="arxiv-id"
                value={arxivId}
                onChange={(e) => setArxivId(e.target.value)}
                placeholder="2405.12345"
                className="font-mono"
              />
            </div>
            <label className="flex items-center gap-2 text-sm text-foreground cursor-pointer">
              <Checkbox
                checked={downloadPdf}
                onCheckedChange={(checked) => setDownloadPdf(checked === true)}
              />
              <span>{t('research.downloadPdfLabel')}</span>
            </label>
          </TabsContent>

          <TabsContent value="doi" className="space-y-4 pt-3">
            <div className="space-y-2">
              <Label htmlFor="doi-id">{t('research.doiLabel')}</Label>
              <Input
                id="doi-id"
                value={doi}
                onChange={(e) => setDoi(e.target.value)}
                placeholder="10.1038/s41586-021-03819-2"
                className="font-mono"
              />
            </div>
            <label className="flex items-center gap-2 text-sm text-foreground cursor-pointer">
              <Checkbox
                checked={downloadPdf}
                onCheckedChange={(checked) => setDownloadPdf(checked === true)}
              />
              <span>{t('research.downloadPdfLabel')}</span>
            </label>
          </TabsContent>

          <TabsContent value="bibtex" className="space-y-4 pt-3">
            <div className="space-y-2">
              <Label htmlFor="bib-file">{t('research.uploadBibFile')}</Label>
              <Input id="bib-file" type="file" accept=".bib,.txt" onChange={(e) => void handleBibFile(e)} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="bib-content">{t('research.bibtexContentLabel')}</Label>
              <Textarea
                id="bib-content"
                value={bibtex}
                onChange={(e) => setBibtex(e.target.value)}
                rows={7}
                className="font-mono text-xs"
                placeholder="@inproceedings{vaswani2017attention, ...}"
              />
            </div>
          </TabsContent>
        </Tabs>

        <div className="space-y-2">
          <Label htmlFor="paper-tags">{t('research.paperTagsLabel')}</Label>
          <Input
            id="paper-tags"
            value={tagsText}
            onChange={(e) => setTagsText(e.target.value)}
            placeholder="VLM, LoRA, Baseline"
          />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={busy}>
            {t('common.cancel')}
          </Button>
          <Button onClick={() => void handleSubmit()} disabled={!canSubmit}>
            {busy && <Loader2 className="h-4 w-4 me-2 animate-spin" />}
            {t('research.importAction')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
