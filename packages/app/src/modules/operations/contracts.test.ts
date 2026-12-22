import { endpoint, live, parseRows, ready, sections, statusMessage } from './contracts';

const byPath = (path: string) => sections.find(s => s.path === path)!;
describe('read-only operations contracts', () => {
  it('only produces bounded, allowlisted GET paths', () => {
    expect(endpoint(byPath('runs'), 50)).toBe('data-ops/runs?limit=50&offset=50');
    expect(endpoint(byPath('schema'), 0)).toBe('data-ops/schema');
    expect(() => endpoint({ path: '../secret', title: '', columns: [] }, 0)).toThrow();
    expect(() => endpoint(byPath('runs'), -1)).toThrow();
    expect(() => endpoint(byPath('runs'), 100001)).toThrow();
  });
  it('does not mistake process liveness for database readiness', () => {
    expect(live({ status: 'ok', service: 'golfdb-developer-api' })).toBe(true);
    expect(ready({ status: 'ok', service: 'golfdb-developer-api' })).toBe(false);
    expect(ready({ status: 'ok', database: 'golfdb_plus', read_only: true })).toBe(true);
    expect(ready({ status: 'ok', database: 'backstage', read_only: true })).toBe(false);
    expect(ready({ status: 'ok', database: 'golfdb_plus', read_only: false })).toBe(false);
  });
  it('preserves empty results, strips unknown fields and rejects missing fields', () => {
    const section = byPath('sources');
    expect(parseRows(section, []).rows).toEqual([]);
    expect(parseRows(section, [{ source_key: 'tour', source_kind: 'api', enabled: false, secret: 'redacted' }]).rows)
      .toEqual([{ source_key: 'tour', source_kind: 'api', enabled: false }]);
    expect(() => parseRows(section, [{ source_key: 'tour' }])).toThrow();
    expect(() => parseRows(section, { error: '503' })).toThrow();
  });
  it('rejects schema identity or count-type drift', () => {
    expect(parseRows(byPath('schema'), { database: 'golfdb_plus', row_count_type: 'estimate', tables: [] }).rows).toEqual([]);
    expect(() => parseRows(byPath('schema'), { database: 'backstage', row_count_type: 'estimate', tables: [] })).toThrow();
  });
  it('rejects active draft schedules and malformed draft wrappers', () => {
    const section = byPath('schedules');
    const schedule = { job: 'test', mode: 'daily', local_time: null, interval_minutes: null, timezone: 'America/Detroit', enabled: false, prerequisites: 'Review' };
    expect(parseRows(section, { version: '1', status: 'draft / disabled', schedules: [schedule] }).version).toBe('1');
    expect(() => parseRows(section, { version: '1', status: 'draft / disabled', schedules: [{ ...schedule, enabled: true }] })).toThrow();
    expect(() => parseRows(section, { version: '1', status: 'active', schedules: [] })).toThrow();
  });
  it('makes rejected requests distinguishable from outages', () => {
    expect(statusMessage(401)).toMatch(/Access denied/);
    expect(statusMessage(403)).toMatch(/Access denied/);
    expect(statusMessage(503)).toMatch(/unavailable/);
  });
});
