export interface PaperMetadataResponse {
  id: string
  source: string
  arxiv_id?: string | null
  doi?: string | null
  authors: string[]
  year?: number | null
  venue?: string | null
  abstract?: string | null
  bib_key: string
  bibtex: string
  code_urls: string[]
  paper_tags: string[]
  created?: string | null
  updated?: string | null
}

export interface PaperImportResponse {
  source_id: string
  command_id?: string | null
  metadata: PaperMetadataResponse
}

export interface BibtexBatchImportResponse {
  imported: PaperImportResponse[]
  count: number
}

export interface NotebookBibtexResponse {
  notebook_id: string
  count: number
  bibtex: string
  entries: PaperMetadataResponse[]
}

export interface MetricDefinition {
  name: string
  higher_is_better: boolean
  unit?: string | null
  decimals: number
}

export interface ExperimentGroupResponse {
  id: string
  notebook: string
  name: string
  description?: string | null
  primary_metrics: MetricDefinition[]
  ablation_factors: string[]
  created?: string | null
  updated?: string | null
}

export type ExperimentRunType = 'reproduction' | 'baseline' | 'ablation' | 'proposed' | 'hpo'
export type ExperimentRunStatus = 'planned' | 'running' | 'matched' | 'completed' | 'failed' | 'discarded'

export interface ExperimentRunResponse {
  id: string
  group: string
  notebook: string
  name: string
  run_type: ExperimentRunType
  status: ExperimentRunStatus
  is_paper_reported: boolean
  model_name?: string | null
  dataset?: string | null
  hyperparams: Record<string, unknown>
  ablation_flags: Record<string, boolean>
  seed?: number | null
  hardware?: string | null
  compute_cost: Record<string, unknown>
  repo_url?: string | null
  git_commit?: string | null
  run_command?: string | null
  metrics: Record<string, unknown>
  reported_metrics: Record<string, unknown>
  metric_deltas: Record<string, number>
  hypothesis?: string | null
  notes?: string | null
  artifacts: Array<Record<string, unknown>>
  source_refs: string[]
  parent_run?: string | null
  created?: string | null
  updated?: string | null
}

export interface ExtractedBaseline {
  model_name?: string | null
  dataset?: string | null
  hyperparams: Record<string, unknown>
  hardware?: string | null
  compute_cost: Record<string, unknown>
  reported_metrics: Record<string, unknown>
  code_urls: string[]
  notes?: string | null
  evidence_quotes: string[]
}

export interface ExtractBaselineResponse {
  extracted: ExtractedBaseline
  paper_run?: ExperimentRunResponse | null
  planned_run?: ExperimentRunResponse | null
}

export interface ExperimentGroupCreateRequest {
  notebook_id: string
  name: string
  description?: string | null
  primary_metrics?: MetricDefinition[]
  ablation_factors?: string[]
}

export interface ExperimentRunCreateRequest {
  group_id: string
  notebook_id: string
  name: string
  run_type?: ExperimentRunType
  status?: ExperimentRunStatus
  is_paper_reported?: boolean
  model_name?: string | null
  dataset?: string | null
  hyperparams?: Record<string, unknown>
  ablation_flags?: Record<string, boolean>
  seed?: number | null
  hardware?: string | null
  compute_cost?: Record<string, unknown>
  repo_url?: string | null
  git_commit?: string | null
  run_command?: string | null
  metrics?: Record<string, unknown>
  reported_metrics?: Record<string, unknown>
  hypothesis?: string | null
  notes?: string | null
  artifacts?: Array<Record<string, unknown>>
  source_refs?: string[]
  parent_run?: string | null
}

export interface ExperimentRunUpdateRequest {
  group_id?: string
  name?: string
  run_type?: ExperimentRunType
  status?: ExperimentRunStatus
  is_paper_reported?: boolean
  model_name?: string | null
  dataset?: string | null
  hyperparams?: Record<string, unknown>
  ablation_flags?: Record<string, boolean>
  seed?: number | null
  hardware?: string | null
  compute_cost?: Record<string, unknown>
  repo_url?: string | null
  git_commit?: string | null
  run_command?: string | null
  metrics?: Record<string, unknown>
  reported_metrics?: Record<string, unknown>
  hypothesis?: string | null
  notes?: string | null
  artifacts?: Array<Record<string, unknown>>
  source_refs?: string[]
  parent_run?: string | null
}

export interface MatrixColumn {
  key: string
  label: string
  prompt_instruction: string
  data_type: string
}

export interface MatrixResponse {
  id: string
  notebook: string
  name: string
  description?: string | null
  columns: MatrixColumn[]
  created?: string | null
  updated?: string | null
}

export interface MatrixCellResponse {
  id: string
  matrix: string
  source: string
  column_key: string
  value: string
  evidence?: string | null
  is_manual: boolean
  status: string
  error_message?: string | null
  updated?: string | null
}

export interface MatrixDetailResponse extends MatrixResponse {
  cells: MatrixCellResponse[]
}

export interface MatrixExtractResponse {
  matrix_id: string
  command_id?: string | null
  status: string
  cells: MatrixCellResponse[]
}

export interface RelatedWorkResponse {
  draft: string
  bibtex: string
  note_id?: string | null
}
