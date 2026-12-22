// Only these GET endpoints and response fields may be displayed. No raw payloads.
export type Section = {
  path: string;
  title: string;
  columns: readonly string[];
  paginated?: boolean;
  envelope?: string;
  details?: readonly string[];
};

export const sections: readonly Section[] = [
  { path: 'schema', title: 'Database dictionary', envelope: 'tables', columns: ['name', 'schema_name', 'estimated_rows'], details: ['columns', 'constraints'] },
  { path: 'sources', title: 'Source registry', columns: ['source_key', 'source_kind', 'enabled'] },
  { path: 'datasets', title: 'Dataset registry', columns: ['dataset_key', 'source_key', 'entity_type', 'grain', 'enabled'], paginated: true },
  { path: 'runs', title: 'Collection runs', columns: ['run_id', 'source_key', 'status', 'started_at', 'finished_at'], paginated: true },
  { path: 'quality', title: 'Data quality', columns: ['issue_id', 'dataset_key', 'severity', 'issue_code', 'detected_at', 'run_id'], paginated: true },
  { path: 'lineage', title: 'Asset lineage', columns: ['source_asset', 'target_asset', 'transformation_version', 'created_at', 'run_id'], paginated: true },
  { path: 'models', title: 'Model registry', columns: ['model_key', 'owner_schema'], paginated: true },
  { path: 'mappings', title: 'Mapping review', envelope: 'mappings', columns: ['source', 'source_file', 'grain', 'job', 'status', 'enabled'], details: ['targets', 'blockers', 'fallback', 'field_candidates'] },
  { path: 'schedules', title: 'Draft schedules', envelope: 'schedules', columns: ['job', 'mode', 'local_time', 'interval_minutes', 'timezone', 'enabled'], details: ['prerequisites'] },
];
export const PAGE_SIZE = 50;
export type Row = Record<string, unknown>;
export const isObject = (value: unknown): value is Row =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export function endpoint(section: Section, offset: number): string {
  if (!sections.includes(section) || !Number.isInteger(offset) || offset < 0 || offset > 100000) {
    throw new Error('Invalid metadata request');
  }
  return section.paginated
    ? `data-ops/${section.path}?limit=${PAGE_SIZE}&offset=${offset}`
    : `data-ops/${section.path}`;
}

export function parseRows(section: Section, response: unknown): { rows: Row[]; version?: string } {
  const envelope = isObject(response) ? response : undefined;
  const raw = section.envelope ? envelope?.[section.envelope] : response;
  const draft = section.path === 'mappings' || section.path === 'schedules';
  if (draft && (envelope?.status !== 'draft / disabled' || typeof envelope.version !== 'string')) {
    throw new Error('Unexpected draft registry');
  }
  if (section.path === 'schema' && (envelope?.database !== 'golfdb_plus' || envelope.row_count_type !== 'estimate')) {
    throw new Error('Unexpected database dictionary');
  }
  if (!Array.isArray(raw) || !raw.every(isObject)) throw new Error('Unexpected metadata response');
  if (section.paginated && raw.length > PAGE_SIZE) throw new Error('Unexpected page size');
  const rows = raw.map(row => {
    if (!section.columns.every(key => Object.prototype.hasOwnProperty.call(row, key))) throw new Error('Missing metadata field');
    if (section.columns.some(key => row[key] !== null && !['string', 'boolean', 'number'].includes(typeof row[key]))) throw new Error('Invalid metadata field');
    if (draft && row.enabled !== false) throw new Error('Unexpected active draft');
    // Unknown fields are discarded even if an upstream contract changes.
    return Object.fromEntries([...section.columns, ...(section.details ?? [])].map(key => [key, row[key]]));
  });
  return { rows, version: draft ? envelope?.version as string : undefined };
}

export function ready(data: unknown): boolean {
  return isObject(data) && data.status === 'ok' && data.database === 'golfdb_plus' && data.read_only === true;
}
export function live(data: unknown): boolean {
  return isObject(data) && data.status === 'ok' && data.service === 'golfdb-developer-api';
}
export function display(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  return ['string', 'number'].includes(typeof value) ? String(value) : '—';
}
export function statusMessage(status: number): string {
  if (status === 401 || status === 403) return 'Access denied or session expired. Sign in again or contact the owner.';
  if (status === 404) return 'Endpoint is not available in this deployment.';
  if (status === 429) return 'Service is rate limited. Retry later.';
  if (status >= 500) return 'Service unavailable or not configured. Check deployment and runtime settings.';
  return `Request failed (HTTP ${status}).`;
}
