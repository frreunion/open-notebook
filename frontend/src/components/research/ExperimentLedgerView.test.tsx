import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { ExperimentLedgerView } from './ExperimentLedgerView'

vi.mock('@/lib/hooks/use-experiments', () => ({
  useExperimentGroups: () => ({
    data: [
      {
        id: 'experiment_group:g1',
        notebook: 'notebook:1',
        name: 'Main Results',
        primary_metrics: [{ name: 'Acc', higher_is_better: true, decimals: 2 }],
        ablation_factors: ['Module A'],
      },
    ],
    isLoading: false,
  }),
  useExperimentRuns: () => ({
    data: [
      {
        id: 'experiment_run:r1',
        group: 'experiment_group:g1',
        notebook: 'notebook:1',
        name: 'Ours-ViT',
        run_type: 'proposed',
        status: 'matched',
        is_paper_reported: false,
        model_name: 'ViT-B/16',
        dataset: 'ImageNet',
        hyperparams: {},
        ablation_flags: { 'Module A': true },
        compute_cost: {},
        metrics: { Acc: 83.4 },
        reported_metrics: { Acc: 83.0 },
        metric_deltas: { Acc: 0.4 },
        artifacts: [],
        source_refs: [],
      },
    ],
    isLoading: false,
  }),
  useCreateExperimentGroup: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteExperimentGroup: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useCreateExperimentRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateExperimentRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteExperimentRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useCloneExperimentRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportExperimentRuns: () => ({ mutateAsync: vi.fn(), isPending: false }),
}))

describe('ExperimentLedgerView', () => {
  it('renders experiment group, run row, metric value, and delta badge', () => {
    const queryClient = new QueryClient()
    render(
      <QueryClientProvider client={queryClient}>
        <ExperimentLedgerView
          notebookId="notebook:1"
          sources={[]}
          experimentSelections={{}}
          onExperimentContextChange={vi.fn()}
        />
      </QueryClientProvider>
    )
    expect(screen.getAllByText('Main Results').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('Ours-ViT')).toBeInTheDocument()
    expect(screen.getByText('ViT-B/16')).toBeInTheDocument()
    expect(screen.getByText('83.4')).toBeInTheDocument()
    expect(screen.getByText('Δ +0.4')).toBeInTheDocument()
  })
})
