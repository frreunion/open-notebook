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
import { Textarea } from '@/components/ui/textarea'
import { Copy, Download, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { papersApi } from '@/lib/api/papers'
import { useTranslation } from '@/lib/hooks/use-translation'

interface BibtexExportDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
}

export function BibtexExportDialog({
  open,
  onOpenChange,
  notebookId,
}: BibtexExportDialogProps) {
  const { t } = useTranslation()
  const [content, setContent] = useState('')
  const [count, setCount] = useState(0)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!open || !notebookId) return
    let active = true
    setLoading(true)
    papersApi
      .exportNotebookBibtex(notebookId)
      .then((res) => {
        if (!active) return
        setContent(res.bibtex)
        setCount(res.count)
      })
      .catch(() => {
        if (!active) return
        toast.error(t('research.actionFailed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [open, notebookId, t])

  const handleCopy = async () => {
    await navigator.clipboard.writeText(content)
    toast.success(t('research.copied'))
  }

  const handleDownload = () => {
    const blob = new Blob([content], { type: 'application/x-bibtex;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'references.bib'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[640px]">
        <DialogHeader>
          <DialogTitle>{t('research.exportBibtexTitle')}</DialogTitle>
          <DialogDescription>
            {t('research.exportBibtexCount', { count })}
          </DialogDescription>
        </DialogHeader>

        {loading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-5 w-5 animate-spin text-teal" />
          </div>
        ) : (
          <Textarea
            readOnly
            value={content}
            rows={14}
            className="font-mono text-xs"
            placeholder={t('research.noBibtexEntries')}
          />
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
