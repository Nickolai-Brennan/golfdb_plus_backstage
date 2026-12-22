import { test, expect } from '@playwright/test';

// This test requires the other two independent repositories to be launched.
test('connected GolfDB+ workspace reaches API and GitHub sign-in', async ({ page }) => {
  test.skip(process.env.GOLFDB_STACK_SMOKE !== '1', 'Run via the coordinated stack launcher');
  await page.goto('http://127.0.0.1:5173/');
  await expect(page.getByRole('main', { name: 'GolfDB+ workspace' })).toBeVisible();
  const health = await page.request.get('http://127.0.0.1:5173/api/health');
  expect(health.status()).toBe(200);
  expect(await health.json()).toEqual({ status: 'ok', service: 'golfdb-developer-api' });

  const link = page.getByRole('link', { name: 'Backstage', exact: true });
  await expect(link).toHaveAttribute('href', 'http://localhost:3000');
  await link.click();
  await expect(page.getByText('Sign in with your authorized GolfDB+ GitHub account')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Enter', exact: true })).toHaveCount(0);
});
