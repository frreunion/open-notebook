import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LiteratureMatrixView } from './LiteratureMatrixView'

vi.mock('@/lib/hooks/use-matrix', () => ({
  useMatrices: () => ({
    data: [{ id: 'literature_matrix:m1', notebook: 'notebook:1', name: 'VLM Matrix', columns: [] }],
    isLoading: false,
  }),
  useMatrixDetail: () => ({
    data: {
      id: 'literature_matrix:m1',
      notebook: 'notebook:1',
      name: 'VLM Matrix',
      columns: [
        { key: 'method', label: 'Method', prompt_instruction: 'Method', data_type: 'text' },
      ],
      cells: [
        {
          id: 'matrix_cell:c1',
          matrix: 'literature_matrix:m1',
          source: 'source:s1',
          column_key: 'method',
          value: 'Cross-attention adapter',
          is_manual: true,
          status: 'completed',
        },
      ],
    },
    isLoading: false,
  }),
  useCreateMatrix: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateMatrix: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteMatrix: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateMatrixCell: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useExtractMatrixCells: () => ({ mutateAsync: vi.fn(), isPending: false }),
}))

describe('LiteratureMatrixView', () => {
  it('renders matrix columns, paper title, and extracted cell value', () => {
    const queryClient = new QueryClient()
    render(
      <QueryClientProvider client={queryClient}>
        <LiteratureMatrixView
          notebookId="notebook:1"
          sources={[
            {
              id: 'source:s1',
              title: 'Flamingo Paper',
              asset: null,
              embedded: true,
              embedded_chunks: 10,
              insights_count: 1,
              created: '2026-01-01T00:00:00Z',
              updated: '2026-01-01T00:00:00Z',
            },
          ]}
        />
      </QueryClientProvider>
    )
    expect(screen.getByText('Method')).toBeInTheDocument()
    expect(screen.getByText('Flamingo Paper')).toBeInTheDocument()
    expect(screen.getByText('Cross-attention adapter')).toBeInTheDocument()
  })
})
