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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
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
import { Copy, Loader2, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { experimentsApi } from '@/lib/api/experiments'
import { useImportExperimentRuns } from '@/lib/hooks/use-experiments'
import { useTranslation } from '@/lib/hooks/use-translation'

interface ExperimentIngestDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  notebookId: string
  groupId: string
}

export function ExperimentIngestDialog({
  open,
  onOpenChange,
  notebookId,
  groupId,
}: ExperimentIngestDialogProps) {
  const { t } = useTranslation()
  const [tab, setTab] = useState<'python' | 'import'>('python')
  const [snippet, setSnippet] = useState('')
  const [loadingSnippet, setLoadingSnippet] = useState(false)
  const [importFormat, setImportFormat] = useState<'csv' | 'json'>('csv')
  const [importContent, setImportContent] = useState('')
  const importRuns = useImportExperimentRuns()

  useEffect(() => {
    if (!open || !groupId) return
    let active = true
    setLoadingSnippet(true)
    experimentsApi
      .getIngestSnippet(groupId)
      .then((res) => {
        if (active) setSnippet(res.snippet)
      })
      .catch(() => {
        if (active) toast.error(t('research.actionFailed'))
      })
      .finally(() => {
        if (active) setLoadingSnippet(false)
      })
    return () => {
      active = false
    }
  }, [open, groupId, t])

  const handleCopy = async () => {
    await navigator.clipboard.writeText(snippet)
    toast.success(t('research.copied'))
  }

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (file.name.toLowerCase().endsWith('.json')) {
      setImportFormat('json')
    } else {
      setImportFormat('csv')
    }
    setImportContent(await file.text())
  }

  const handleImport = async () => {
    if (!importContent.trim()) return
    await importRuns.mutateAsync({
      group_id: groupId,
      notebook_id: notebookId,
      format: importFormat,
      content: importContent.trim(),
    })
    setImportContent('')
    onOpenChange(false)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[660px]">
        <DialogHeader>
          <DialogTitle>{t('research.ingestTitle')}</DialogTitle>
          <DialogDescription>{t('research.ingestDesc')}</DialogDescription>
        </DialogHeader>

        <Tabs value={tab} onValueChange={(v) => setTab(v as 'python' | 'import')}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="python">{t('research.tabPythonSnippet')}</TabsTrigger>
            <TabsTrigger value="import">{t('research.tabCsvJsonImport')}</TabsTrigger>
          </TabsList>

          <TabsContent value="python" className="space-y-3 pt-3">
            {loadingSnippet ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-5 w-5 animate-spin text-teal" />
              </div>
            ) : (
              <Textarea readOnly value={snippet} rows={14} className="font-mono text-xs" />
            )}
            <div className="flex justify-end">
              <Button variant="outline" onClick={() => void handleCopy()} disabled={!snippet}>
                <Copy className="h-4 w-4 me-2" />
                {t('research.copy')}
              </Button>
            </div>
          </TabsContent>

          <TabsContent value="import" className="space-y-3 pt-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <Label>{t('research.importFormatLabel')}</Label>
                <Select value={importFormat} onValueChange={(v) => setImportFormat(v as 'csv' | 'json')}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="csv">{t('research.formatCsv')}</SelectItem>
                    <SelectItem value="json">{t('research.formatJson')}</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1">
                <Label htmlFor="runs-file">{t('research.uploadRunsFile')}</Label>
                <Input id="runs-file" type="file" accept=".csv,.json" onChange={(e) => void handleFile(e)} />
              </div>
            </div>
            <Textarea
              value={importContent}
              onChange={(e) => setImportContent(e.target.value)}
              rows={9}
              className="font-mono text-xs"
              placeholder="name,model,dataset,lr,batch_size,Acc,Loss"
            />
            <DialogFooter>
              <Button variant="outline" onClick={() => onOpenChange(false)}>
                {t('common.cancel')}
              </Button>
              <Button
                onClick={() => void handleImport()}
                disabled={importRuns.isPending || !importContent.trim()}
              >
                {importRuns.isPending ? (
                  <Loader2 className="h-4 w-4 me-2 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4 me-2" />
                )}
                {t('research.importAction')}
              </Button>
            </DialogFooter>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
