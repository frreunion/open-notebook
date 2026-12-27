'use client'

import { useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Dialog,
  DialogContent,
  DialogDescription,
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
  Copy,
  Download,
  FileCode2,
  Loader2,
  Lock,
  Plus,
  Sparkles,
  Table2,
  Trash2,
} from 'lucide-react'
import { toast } from 'sonner'
import { LoadingSpinner } from '@/components/common/LoadingSpinner'
import { matrixApi } from '@/lib/api/matrix'
import {
  useCreateMatrix,
  useDeleteMatrix,
  useExtractMatrixCells,
  useMatrices,
  useMatrixDetail,
  useUpdateMatrix,
  useUpdateMatrixCell,
} from '@/lib/hooks/use-matrix'
import { useTranslation } from '@/lib/hooks/use-translation'
import type { SourceListResponse } from '@/lib/types/api'
import type { MatrixCellResponse, MatrixColumn } from '@/lib/types/research'
import { RelatedWorkDialog } from './RelatedWorkDialog'

interface LiteratureMatrixViewProps {
  notebookId: string
  sources: SourceListResponse[]
}

export function LiteratureMatrixView({
  notebookId,
  sources,
}: LiteratureMatrixViewProps) {
  const { t } = useTranslation()
  const { data: matrices = [], isLoading: listLoading } = useMatrices(notebookId)
  const [activeMatrixId, setActiveMatrixId] = useState<string>('')
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([])

  const [createDialogOpen, setCreateDialogOpen] = useState(false)
  const [newMatrixName, setNewMatrixName] = useState('')

  const [columnDialogOpen, setColumnDialogOpen] = useState(false)
  const [newColLabel, setNewColLabel] = useState('')
  const [newColPrompt, setNewColPrompt] = useState('')

  const [editingCell, setEditingCell] = useState<{
    sourceId: string
    sourceTitle: string
    column: MatrixColumn
    cell?: MatrixCellResponse
  } | null>(null)
  const [cellValue, setCellValue] = useState('')
  const [cellEvidence, setCellEvidence] = useState('')

  const [exportOpen, setExportOpen] = useState(false)
  const [exportFormat, setExportFormat] = useState<'latex' | 'markdown' | 'csv'>('latex')
  const [exportContent, setExportContent] = useState('')
  const [exportLoading, setExportLoading] = useState(false)

  const [relatedWorkOpen, setRelatedWorkOpen] = useState(false)

  const createMatrix = useCreateMatrix(notebookId)
  const updateMatrix = useUpdateMatrix(notebookId)
  const deleteMatrix = useDeleteMatrix(notebookId)
  const updateCell = useUpdateMatrixCell()
  const extractCells = useExtractMatrixCells()

  useEffect(() => {
    if (matrices.length > 0 && !matrices.some((m) => m.id === activeMatrixId)) {
      setActiveMatrixId(matrices[0].id)
    } else if (matrices.length === 0) {
      setActiveMatrixId('')
    }
  }, [matrices, activeMatrixId])

  const { data: detail, isLoading: detailLoading } = useMatrixDetail(activeMatrixId || null)

  const cellMap = useMemo(() => {
    const map = new Map<string, MatrixCellResponse>()
    for (const cell of detail?.cells ?? []) {
      map.set(`${cell.source}::${cell.column_key}`, cell)
    }
    return map
  }, [detail])

  useEffect(() => {
    if (!exportOpen || !activeMatrixId) return
    let active = true
    setExportLoading(true)
    matrixApi
      .exportMatrix(activeMatrixId, {
        format: exportFormat,
        source_ids: selectedSourceIds.length > 0 ? selectedSourceIds : undefined,
      })
      .then((res) => {
        if (active) setExportContent(res.content)
      })
      .catch(() => {
        if (active) toast.error(t('research.actionFailed'))
      })
      .finally(() => {
        if (active) setExportLoading(false)
      })
    return () => {
      active = false
    }
  }, [exportOpen, activeMatrixId, exportFormat, selectedSourceIds, t])

  const handleCreateMatrix = async () => {
    if (!newMatrixName.trim()) return
    const created = await createMatrix.mutateAsync({ name: newMatrixName.trim() })
    setActiveMatrixId(created.id)
    setNewMatrixName('')
    setCreateDialogOpen(false)
  }

  const handleAddColumn = async () => {
    if (!detail || !newColLabel.trim()) return
    const key =
      newColLabel
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '_')
        .replace(/^_|_$/g, '') || `col_${Date.now()}`
    const nextCols: MatrixColumn[] = [
      ...(detail.columns ?? []),
      {
        key,
        label: newColLabel.trim(),
        prompt_instruction: newColPrompt.trim() || newColLabel.trim(),
        data_type: 'text',
      },
    ]
    await updateMatrix.mutateAsync({ matrixId: detail.id, data: { columns: nextCols } })
    setNewColLabel('')
    setNewColPrompt('')
    setColumnDialogOpen(false)
  }

  const handleExtract = async () => {
    if (!detail) return
    const targetSources =
      selectedSourceIds.length > 0 ? selectedSourceIds : sources.map((s) => s.id)
    if (targetSources.length === 0) return
    await extractCells.mutateAsync({
      matrixId: detail.id,
      data: {
        source_ids: targetSources,
        async_processing: false,
      },
    })
  }

  const handleSaveCell = async () => {
    if (!detail || !editingCell) return
    await updateCell.mutateAsync({
      matrixId: detail.id,
      data: {
        source_id: editingCell.sourceId,
        column_key: editingCell.column.key,
        value: cellValue,
        evidence: cellEvidence.trim() || null,
      },
    })
    setEditingCell(null)
  }

  const handleCopyExport = async () => {
    await navigator.clipboard.writeText(exportContent)
    toast.success(t('research.copied'))
  }

  const handleDownloadExport = () => {
    const ext = exportFormat === 'latex' ? 'tex' : exportFormat === 'markdown' ? 'md' : 'csv'
    const blob = new Blob([exportContent], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `literature_matrix.${ext}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Card className="flex flex-col h-full min-h-0">
      <CardHeader className="pb-3 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Table2 className="h-4 w-4 text-teal shrink-0" />
            <CardTitle className="text-base">{t('research.literatureMatrix')}</CardTitle>
            {matrices.length > 0 && (
              <Select value={activeMatrixId} onValueChange={setActiveMatrixId}>
                <SelectTrigger className="w-52 h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {matrices.map((m) => (
                    <SelectItem key={m.id} value={m.id}>
                      {m.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" variant="outline" onClick={() => setCreateDialogOpen(true)}>
              <Plus className="h-3.5 w-3.5 me-1" />
              {t('research.newMatrix')}
            </Button>
            {detail && (
              <>
                <Button size="sm" variant="outline" onClick={() => setColumnDialogOpen(true)}>
                  <Plus className="h-3.5 w-3.5 me-1" />
                  {t('research.addColumn')}
                </Button>
                <Button
                  size="sm"
                  disabled={extractCells.isPending || sources.length === 0}
                  onClick={() => void handleExtract()}
                >
                  {extractCells.isPending ? (
                    <Loader2 className="h-3.5 w-3.5 me-1 animate-spin" />
                  ) : (
                    <Sparkles className="h-3.5 w-3.5 me-1" />
                  )}
                  {t('research.batchExtract')}
                </Button>
                <Button size="sm" variant="outline" onClick={() => setExportOpen(true)}>
                  <FileCode2 className="h-3.5 w-3.5 me-1" />
                  {t('research.exportLatex')}
                </Button>
                <Button size="sm" variant="outline" onClick={() => setRelatedWorkOpen(true)}>
                  <Sparkles className="h-3.5 w-3.5 me-1 text-teal" />
                  {t('research.relatedWorkAction')}
                </Button>
                <Button
                  size="icon"
                  variant="ghost"
                  className="h-8 w-8 text-destructive hover:text-destructive"
                  onClick={() => void deleteMatrix.mutateAsync(detail.id)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </>
            )}
          </div>
        </div>
      </CardHeader>

      <CardContent className="flex-1 overflow-auto">
        {listLoading || detailLoading ? (
          <div className="flex justify-center py-12">
            <LoadingSpinner size="md" />
          </div>
        ) : !detail ? (
          <div className="flex flex-col items-center justify-center py-12 text-center gap-3">
            <Table2 className="h-8 w-8 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">{t('research.noMatricesYet')}</p>
            <Button size="sm" onClick={() => setCreateDialogOpen(true)}>
              <Plus className="h-3.5 w-3.5 me-1" />
              {t('research.newMatrix')}
            </Button>
          </div>
        ) : sources.length === 0 ? (
          <div className="text-center py-12 text-sm text-muted-foreground">
            {t('research.noSourcesForMatrix')}
          </div>
        ) : (
          <div className="overflow-x-auto border border-border rounded-md">
            <table className="w-full text-xs border-collapse">
              <thead className="bg-muted/50 border-b border-border">
                <tr>
                  <th className="p-2 text-start w-8">
                    <Checkbox
                      checked={sources.length > 0 && selectedSourceIds.length === sources.length}
                      onCheckedChange={(checked) =>
                        setSelectedSourceIds(checked === true ? sources.map((s) => s.id) : [])
                      }
                    />
                  </th>
                  <th className="p-2 text-start font-medium min-w-[200px]">{t('research.paperColumn')}</th>
                  {(detail.columns ?? []).map((col) => (
                    <th key={col.key} className="p-2 text-start font-medium min-w-[180px]">
                      {col.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {sources.map((src) => (
                  <tr key={src.id} className="hover:bg-muted/20 align-top">
                    <td className="p-2">
                      <Checkbox
                        checked={selectedSourceIds.includes(src.id)}
                        onCheckedChange={(checked) =>
                          setSelectedSourceIds((prev) =>
                            checked === true
                              ? prev.includes(src.id)
                                ? prev
                                : [...prev, src.id]
                              : prev.filter((id) => id !== src.id)
                          )
                        }
                      />
                    </td>
                    <td className="p-2 font-medium text-foreground">
                      <div className="line-clamp-2">{src.title || src.id}</div>
                    </td>
                    {(detail.columns ?? []).map((col) => {
                      const cell = cellMap.get(`${src.id}::${col.key}`)
                      return (
                        <td
                          key={col.key}
                          className="p-2 cursor-pointer hover:bg-muted/40 transition-colors"
                          onClick={() => {
                            setEditingCell({
                              sourceId: src.id,
                              sourceTitle: src.title || src.id,
                              column: col,
                              cell,
                            })
                            setCellValue(cell?.value ?? '')
                            setCellEvidence(cell?.evidence ?? '')
                          }}
                        >
                          <div className="flex items-start justify-between gap-1">
                            <span className="line-clamp-3 whitespace-pre-wrap text-foreground">
                              {cell?.value || (
                                <span className="text-muted-foreground">--</span>
                              )}
                            </span>
                            {cell?.is_manual && (
                              <Lock className="h-3 w-3 text-gold shrink-0 mt-0.5" />
                            )}
                          </div>
                          {cell?.status === 'failed' && (
                            <Badge variant="outline" className="mt-1 text-[10px] text-destructive">
                              {t('common.failed')}
                            </Badge>
                          )}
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

      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="sm:max-w-[440px]">
          <DialogHeader>
            <DialogTitle>{t('research.newMatrix')}</DialogTitle>
            <DialogDescription>{t('research.defaultDlColumnsDesc')}</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="matrix-name">{t('research.matrixNameLabel')}</Label>
            <Input
              id="matrix-name"
              value={newMatrixName}
              onChange={(e) => setNewMatrixName(e.target.value)}
              placeholder="Efficient LLM Methods Comparison"
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              {t('common.cancel')}
            </Button>
            <Button
              onClick={() => void handleCreateMatrix()}
              disabled={createMatrix.isPending || !newMatrixName.trim()}
            >
              {t('common.save')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={columnDialogOpen} onOpenChange={setColumnDialogOpen}>
        <DialogContent className="sm:max-w-[440px]">
          <DialogHeader>
            <DialogTitle>{t('research.addColumn')}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1">
              <Label htmlFor="col-label">{t('research.columnLabel')}</Label>
              <Input
                id="col-label"
                value={newColLabel}
                onChange={(e) => setNewColLabel(e.target.value)}
                placeholder="Memory Footprint"
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="col-prompt">{t('research.columnPromptLabel')}</Label>
              <Textarea
                id="col-prompt"
                value={newColPrompt}
                onChange={(e) => setNewColPrompt(e.target.value)}
                rows={3}
                placeholder="Peak VRAM or memory reduction compared to baseline"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setColumnDialogOpen(false)}>
              {t('common.cancel')}
            </Button>
            <Button
              onClick={() => void handleAddColumn()}
              disabled={updateMatrix.isPending || !newColLabel.trim()}
            >
              {t('common.save')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={Boolean(editingCell)} onOpenChange={(o) => !o && setEditingCell(null)}>
        <DialogContent className="sm:max-w-[560px]">
          <DialogHeader>
            <DialogTitle>{editingCell?.column.label}</DialogTitle>
            <DialogDescription>{editingCell?.sourceTitle}</DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1">
              <Label htmlFor="cell-value">{t('research.cellValueLabel')}</Label>
              <Textarea
                id="cell-value"
                value={cellValue}
                onChange={(e) => setCellValue(e.target.value)}
                rows={4}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="cell-evidence">{t('research.cellEvidenceLabel')}</Label>
              <Textarea
                id="cell-evidence"
                value={cellEvidence}
                onChange={(e) => setCellEvidence(e.target.value)}
                rows={3}
                className="text-xs font-mono"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditingCell(null)}>
              {t('common.cancel')}
            </Button>
            <Button onClick={() => void handleSaveCell()} disabled={updateCell.isPending}>
              {t('common.save')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={exportOpen} onOpenChange={setExportOpen}>
        <DialogContent className="sm:max-w-[680px]">
          <DialogHeader>
            <DialogTitle>{t('research.exportMatrixTitle')}</DialogTitle>
          </DialogHeader>
          <Tabs value={exportFormat} onValueChange={(v) => setExportFormat(v as 'latex' | 'markdown' | 'csv')}>
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="latex">{t('research.formatLatex')}</TabsTrigger>
              <TabsTrigger value="markdown">{t('research.formatMarkdown')}</TabsTrigger>
              <TabsTrigger value="csv">{t('research.formatCsv')}</TabsTrigger>
            </TabsList>
          </Tabs>
          {exportLoading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="h-5 w-5 animate-spin text-teal" />
            </div>
          ) : (
            <Textarea readOnly value={exportContent} rows={12} className="font-mono text-xs" />
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => void handleCopyExport()} disabled={!exportContent}>
              <Copy className="h-4 w-4 me-2" />
              {t('research.copy')}
            </Button>
            <Button onClick={handleDownloadExport} disabled={!exportContent}>
              <Download className="h-4 w-4 me-2" />
              {t('research.download')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {detail && (
        <RelatedWorkDialog
          open={relatedWorkOpen}
          onOpenChange={setRelatedWorkOpen}
          matrixId={detail.id}
          sourceIds={selectedSourceIds}
        />
      )}
    </Card>
  )
}
