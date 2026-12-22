import { discoveryApiRef, fetchApiRef } from '@backstage/core-plugin-api';
import { renderInTestApp } from '@backstage/frontend-test-utils';
import { screen, waitFor } from '@testing-library/react';
import { OperationsPage } from './OperationsPage';

const response = (status: number, data: unknown) => ({
  status, ok: status >= 200 && status < 300, json: async () => data,
}) as Response;

describe('OperationsPage', () => {
  it('renders verified service checks and database metadata without a raw payload', async () => {
    const fetch = jest.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/readiness')) return response(200, { status: 'ok', database: 'golfdb_plus', read_only: true });
      if (url.endsWith('/schema')) return response(200, {
        database: 'golfdb_plus', row_count_type: 'estimate',
        tables: [{ name: 'reference.player', schema_name: 'reference', estimated_rows: 123, columns: [], constraints: [], secret: 'do-not-render' }],
      });
      return response(200, { status: 'ok', service: 'golfdb-developer-api' });
    });
    renderInTestApp(<OperationsPage />, {
      apis: [[discoveryApiRef, { getBaseUrl: async () => 'https://example.invalid/api/proxy' }], [fetchApiRef, { fetch }]],
    });
    expect(await screen.findByText('reference.player')).toBeInTheDocument();
    await waitFor(() => expect(screen.getAllByText('Verified')).toHaveLength(3));
    expect(screen.queryByText('do-not-render')).not.toBeInTheDocument();
    expect(fetch.mock.calls.length).toBeGreaterThanOrEqual(4);
  });
  it('shows denial without records instead of fabricating status', async () => {
    renderInTestApp(<OperationsPage />, {
      apis: [[discoveryApiRef, { getBaseUrl: async () => 'https://example.invalid/api/proxy' }],
        [fetchApiRef, { fetch: async () => response(403, { detail: 'secret upstream response' }) }]],
    });
    await waitFor(() => expect(screen.getAllByText(/Access denied or session expired/).length).toBeGreaterThanOrEqual(1));
    expect(screen.queryByText('Verified')).not.toBeInTheDocument();
    expect(screen.queryByText('secret upstream response')).not.toBeInTheDocument();
  });
});
