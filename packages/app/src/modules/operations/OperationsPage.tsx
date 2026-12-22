import { useCallback, useEffect, useState } from 'react';
import { discoveryApiRef, fetchApiRef, useApi } from '@backstage/core-plugin-api';
import {
  Box, Button, Card, CardContent, Chip, Grid, LinearProgress, MenuItem,
  Paper, TextField, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Typography, makeStyles,
} from '@material-ui/core';
import { Link } from '@backstage/core-components';
import {
  display, endpoint, isObject, live, PAGE_SIZE, parseRows, ready,
  Row, Section, sections, statusMessage,
} from './contracts';

const useStyles = makeStyles(theme => ({
  main: { padding: theme.spacing(3), maxWidth: 1440, margin: '0 auto' },
  toolbar: { display: 'flex', gap: theme.spacing(2), flexWrap: 'wrap', alignItems: 'center' },
  card: { height: '100%', borderTop: '3px solid #357c59' },
  table: { minWidth: 700, '& td': { overflowWrap: 'anywhere', verticalAlign: 'top' } },
  detail: { padding: theme.spacing(2), marginTop: theme.spacing(2) },
}));

type Result<T> = { state: 'loading' | 'ok' | 'error'; value?: T; message?: string; checked?: string };
const checks = [
  { title: 'Current API', route: 'legacy-health', validate: live, repo: 'golfdb_plus_backstage', note: 'Legacy API process liveness only.' },
  { title: 'Independent API', route: 'independent-health', validate: live, repo: 'golfdb_plus_backend', note: 'Independent service; no traffic cutover implied.' },
  { title: 'Neon readiness', route: 'data-ops/readiness', validate: ready, repo: 'golfdb_plus_backend', note: 'Current API verifies database and read-only transaction.' },
] as const;

// Use Backstage's authenticated fetch; the developer credential never enters the browser.
function useMetadataRequest() {
  const discovery = useApi(discoveryApiRef);
  const fetchApi = useApi(fetchApiRef);
  return useCallback(async (path: string, signal: AbortSignal): Promise<unknown> => {
    const base = await discovery.getBaseUrl('proxy');
    const response = await fetchApi.fetch(`${base}/${path}`, {
      method: 'GET',
      cache: 'no-store',
      signal,
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) throw new Error(statusMessage(response.status));
    try { return await response.json(); } catch { throw new Error('Unexpected API response format.'); }
  }, [discovery, fetchApi]);
}

function useResult<T>(load: (signal: AbortSignal) => Promise<T>, generation: number): Result<T> {
  const [result, setResult] = useState<Result<T>>({ state: 'loading' });
  useEffect(() => {
    let current = true;
    const controller = new AbortController();
    setResult({ state: 'loading' }); // Never show stale data as current.
    const timer = setTimeout(() => {
      controller.abort();
      if (current) setResult({ state: 'error', message: 'Request timed out. Retry after checking the service.', checked: new Date().toISOString() });
    }, 30_000);
    load(controller.signal).then(value => {
      if (current && !controller.signal.aborted) setResult({ state: 'ok', value, checked: new Date().toISOString() });
    }).catch(error => {
      if (current && !controller.signal.aborted) setResult({
        state: 'error', message: error instanceof Error ? error.message : 'Request failed.',
        checked: new Date().toISOString(),
      });
    }).finally(() => clearTimeout(timer));
    return () => { current = false; clearTimeout(timer); controller.abort(); };
  }, [load, generation]);
  return result;
}

function HealthCard({ check, generation }: { check: typeof checks[number]; generation: number }) {
  const classes = useStyles();
  const request = useMetadataRequest();
  const load = useCallback(async (signal: AbortSignal) => {
    const data = await request(check.route, signal);
    if (!check.validate(data)) throw new Error('Unexpected service identity or readiness response.');
    return true;
  }, [check, request]);
  const result = useResult(load, generation);
  return (
    <Card variant="outlined" className={classes.card}>
      <CardContent>
        <Typography variant="h6">{check.title}</Typography>
        <Box my={1}>
          <Chip size="small" color={result.state === 'ok' ? 'primary' : 'default'}
            label={result.state === 'ok' ? 'Verified' : result.state === 'loading' ? 'Checking' : 'Not verified'} />
        </Box>
        <Typography color="textSecondary" variant="body2">{check.note}</Typography>
        {result.state === 'error' && <Typography color="error" variant="body2">{result.message}</Typography>}
        {result.checked && <Typography variant="caption" display="block">Checked {new Date(result.checked).toLocaleString()}</Typography>}
        <Box mt={1}><Link to={`https://github.com/Nickolai-Brennan/${check.repo}`}>Source repository</Link></Box>
      </CardContent>
    </Card>
  );
}

// Render only explicitly approved detail fields, not arbitrary upstream objects.
const nestedFields: Record<string, string[]> = {
  columns: ['name', 'type', 'nullable'],
  constraints: ['type', 'name', 'definition'],
  field_candidates: ['source_path', 'destination', 'transform', 'evidence', 'approved'],
};
function Details({ row, section }: { row: Row; section: Section }) {
  const classes = useStyles();
  return <Paper variant="outlined" className={classes.detail}>
    <Typography variant="h6">Record details</Typography>
    {section.details?.map(key => {
      const value = row[key];
      return <Box key={key} mt={2}>
        <Typography variant="subtitle2">{key.replace(/_/g, ' ')}</Typography>
        {Array.isArray(value) ? (
          nestedFields[key] ? (
            <TableContainer><Table size="small"><TableHead><TableRow>
              {nestedFields[key].map(field => <TableCell key={field}>{field.replace(/_/g, ' ')}</TableCell>)}
            </TableRow></TableHead><TableBody>
              {value.filter(isObject).map((item, i) => <TableRow key={i}>
                {nestedFields[key].map(field => <TableCell key={field}>{display(item[field])}</TableCell>)}
              </TableRow>)}
            </TableBody></Table></TableContainer>
          ) : <ul>{value.filter(x => typeof x === 'string').map((item, i) => <li key={i}>{item}</li>)}</ul>
        ) : <Typography variant="body2">{display(value)}</Typography>}
      </Box>;
    })}
  </Paper>;
}

function Registry({ section, generation }: { section: Section; generation: number }) {
  const classes = useStyles();
  const request = useMetadataRequest();
  const [offset, setOffset] = useState(0);
  const [filter, setFilter] = useState('');
  const [selected, setSelected] = useState<number | null>(null);
  const load = useCallback(async (signal: AbortSignal) => parseRows(section, await request(endpoint(section, offset), signal)), [section, offset, request]);
  const result = useResult(load, generation);
  const rows = result.value?.rows ?? [];
  const visible = rows.map((row, index) => ({ row, index })).filter(({ row }) =>
    section.columns.some(field => display(row[field]).toLowerCase().includes(filter.toLowerCase())));
  useEffect(() => { setSelected(null); }, [offset, generation, filter]);
  return <Box mt={2}>
    <Typography variant="h6">{section.title}</Typography>
    {section.path === 'schema' && <Typography variant="body2" color="textSecondary">Row counts are PostgreSQL estimates; click Details for columns and constraints.</Typography>}
    {(section.path === 'mappings' || section.path === 'schedules') && <Box p={2} bgcolor="action.hover"><Typography variant="body2">Draft only. No active jobs or mapping approvals. {result.value?.version && `Register version: ${result.value.version}`}</Typography></Box>}
    {result.state === 'loading' && <Box mt={2}><LinearProgress aria-label="Loading registry" /></Box>}
    {result.state === 'error' && <Typography role="alert" color="error">{result.message}</Typography>}
    {result.state === 'ok' && <>
      <Box my={2} className={classes.toolbar}>
        <TextField size="small" variant="outlined" label="Filter loaded records" value={filter} onChange={e => setFilter(e.target.value)} />
        <Typography variant="body2" color="textSecondary">{visible.length} of {rows.length} loaded · fetched {new Date(result.checked!).toLocaleString()}</Typography>
      </Box>
      <TableContainer component={Paper} variant="outlined">
        <Table size="small" className={classes.table} aria-label={section.title}>
          <TableHead><TableRow>{section.columns.map(key => <TableCell key={key}>{key.replace(/_/g, ' ')}</TableCell>)}{section.details && <TableCell>Inspect</TableCell>}</TableRow></TableHead>
          <TableBody>
            {visible.map(({ row, index }) => <TableRow hover selected={selected === index} key={index}>
              {section.columns.map(key => <TableCell key={key}>{display(row[key])}</TableCell>)}
              {section.details && <TableCell><Button size="small" onClick={() => setSelected(selected === index ? null : index)}>{selected === index ? 'Close' : 'Details'}</Button></TableCell>}
            </TableRow>)}
            {!visible.length && <TableRow><TableCell colSpan={section.columns.length + (section.details ? 1 : 0)}>{rows.length ? 'No matches in the loaded records.' : 'No records returned.'}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      {section.paginated && <Box my={2} className={classes.toolbar}>
        <Button variant="outlined" disabled={offset === 0} onClick={() => setOffset(n => Math.max(0, n - PAGE_SIZE))}>Previous</Button>
        <Typography variant="body2">{rows.length ? `Records ${offset + 1}–${offset + rows.length}` : `Offset ${offset}`}</Typography>
        <Button variant="outlined" disabled={rows.length < PAGE_SIZE || offset >= 100000} onClick={() => setOffset(n => n + PAGE_SIZE)}>Next</Button>
      </Box>}
      {selected !== null && rows[selected] && <Details row={rows[selected]} section={section} />}
    </>}
  </Box>;
}

export function OperationsPage() {
  const classes = useStyles();
  const [generation, setGeneration] = useState(0);
  const [active, setActive] = useState(sections[0].path);
  const section = sections.find(s => s.path === active) ?? sections[0];
  return <Box className={classes.main}>
    <Box className={classes.toolbar} mb={2}>
      <Box flex="1"><Typography variant="h5">Platform operations</Typography><Typography color="textSecondary">Read-only service checks and data governance</Typography></Box>
      <Button variant="outlined" color="primary" onClick={() => setGeneration(n => n + 1)}>Refresh checks and registry</Button>
    </Box>
    <Grid container spacing={2}>{checks.map(check => <Grid item xs={12} md={4} key={check.route}><HealthCard check={check} generation={generation} /></Grid>)}</Grid>
    <Box my={3} className={classes.toolbar}>
      <Link to="/">Software catalog</Link>
      <Link to="/api-docs">API documentation</Link>
      <Link to="https://github.com/Nickolai-Brennan/golfdb_plus_backstage/tree/main/docs">Runbooks</Link>
      <Link to="https://github.com/Nickolai-Brennan/golfdb_plus_frontend/actions">Frontend CI</Link>
      <Link to="https://github.com/Nickolai-Brennan/golfdb_plus_backend/actions">Backend CI</Link>
    </Box>
    <TextField select fullWidth variant="outlined" label="Operations registry" value={active} onChange={e => setActive(e.target.value)}>
      {sections.map(item => <MenuItem key={item.path} value={item.path}>{item.title}</MenuItem>)}
    </TextField>
    <Registry key={section.path} section={section} generation={generation} />
  </Box>;
}
