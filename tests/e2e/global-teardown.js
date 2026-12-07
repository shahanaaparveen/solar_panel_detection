import { execFileSync } from 'node:child_process';
import { realpathSync, rmSync } from 'node:fs';
import path from 'node:path';
import { tmpdir } from 'node:os';

export default async function globalTeardown() {
  const dbName = process.env.SOLAR_E2E_DB_NAME || '';
  // Drop only the unique database created for this single Playwright run.
  try {
    if (/^solar_inspect_playwright_[a-f0-9]{32}$/.test(dbName)) {
      execFileSync('docker', [
        'exec', 'solar-inspect-mongodb', 'mongosh', dbName, '--quiet',
        '--eval', 'db.dropDatabase()',
      ], { stdio: 'ignore' });
    }
  } catch {
    // Preserve the test result if Docker was stopped externally during teardown.
  }

  const uploadTemp = process.env.SOLAR_E2E_UPLOAD_DIR || '';
  if (/^solar-inspect-playwright-uploads-[a-f0-9-]{36}$/.test(path.basename(uploadTemp))) {
    const tempRoot = realpathSync(tmpdir());
    const candidate = path.resolve(uploadTemp);
    if (candidate.startsWith(`${tempRoot}${path.sep}`)) rmSync(candidate, { recursive: true, force: true });
  }
}
