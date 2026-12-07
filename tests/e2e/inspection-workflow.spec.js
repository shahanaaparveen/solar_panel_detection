import { test, expect } from '@playwright/test';
import path from 'node:path';
import { readFileSync, writeFileSync } from 'node:fs';

const fixtureDir = path.join(process.cwd(), 'tests', 'e2e', 'fixtures');
const rgbImagePath = process.env.SOLAR_E2E_RGB_PATH || path.join(fixtureDir, 'rgb-test.png');
const thermalImagePath = process.env.SOLAR_E2E_THERMAL_PATH || path.join(fixtureDir, 'thermal-test.png');
const projectName = `Browser verified inspection ${Date.now()}`;
const apiBaseUrl = process.env.SOLAR_E2E_API_BASE_URL || 'http://127.0.0.1:8000/api';
let projectId;

function imageMimeType(filePath) {
  const extension = path.extname(filePath).toLowerCase();
  return ({ '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.tif': 'image/tiff', '.tiff': 'image/tiff' })[extension];
}

test.afterEach(async ({ request }) => {
  if (!projectId) return;
  await request.delete(`${apiBaseUrl}/projects/${projectId}`);
  projectId = undefined;
});

async function waitForJob(request, projectId, jobId) {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    const response = await request.get(`${apiBaseUrl}/projects/${projectId}/analysis/${jobId}`);
    const job = await response.json();
    if (!['PENDING', 'PROCESSING'].includes(job.status)) return job;
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw new Error(`Analysis job ${jobId} did not reach a terminal state.`);
}

test('browser upload, degraded analysis, mapping, registration, and incomplete report persist by job', async ({ page, request }, testInfo) => {
  const uploadResponses = [];
  const browserEvidence = { consoleErrors: [], pageErrors: [], failedRequests: [], responses: [] };
  let firstJobId;
  page.on('console', message => { if (message.type() === 'error') browserEvidence.consoleErrors.push(message.text()); });
  page.on('pageerror', error => browserEvidence.pageErrors.push(error.message));
  page.on('requestfailed', requestEvent => browserEvidence.failedRequests.push({
    url: requestEvent.url(), error: requestEvent.failure()?.errorText,
  }));
  page.on('response', response => {
    browserEvidence.responses.push({ url: response.url(), status: response.status() });
    if (response.url().includes('/upload')) uploadResponses.push(response.status());
  });

  await page.goto('/');
  await page.getByRole('button', { name: 'Login' }).click();
  await page.getByRole('button', { name: 'New Project' }).click();
  await page.getByPlaceholder('e.g. SunPower Pvt. Ltd.').fill('E2E Solar Operations');
  await page.getByPlaceholder('e.g. Solar Farm – North').fill(projectName);
  await page.getByPlaceholder('e.g. Chennai, Tamil Nadu').fill('Test site');
  await page.getByPlaceholder('e.g. Rahul Sharma').fill('Playwright Operator');
  const createProjectResponse = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/projects'));
  await page.getByRole('button', { name: /Next — Upload Images/ }).click();
  projectId = (await (await createProjectResponse).json())._id;

  const fileInputs = page.locator('input[type="file"]');
  // Use one capture stem so the application can attempt the intended RGB/thermal pairing.
  await fileInputs.nth(1).setInputFiles({ name: 'flight-001.png', mimeType: imageMimeType(thermalImagePath), buffer: readFileSync(thermalImagePath) });
  await fileInputs.nth(3).setInputFiles({ name: 'flight-001.jpg', mimeType: imageMimeType(rgbImagePath), buffer: readFileSync(rgbImagePath) });
  await expect(page.getByText('1 thermal · 1 RGB selected')).toBeVisible();
  await page.getByRole('button', { name: /Confirm & Continue/ }).click();
  await expect.poll(() => uploadResponses.length).toBe(2);
  expect(uploadResponses).toEqual([200, 200]);
  await expect(page.getByText(/Job PARTIALLY_COMPLETED/)).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText('Model unavailable').first()).toBeVisible();
  await expect(page.getByText(/Model weights unavailable/).first()).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('phase13-model-unavailable.png'), fullPage: true });
  await page.getByRole('button', { name: /RGB Images/ }).click();
  await expect(page.getByText('Model unavailable').first()).toBeVisible();
  await page.getByRole('button', { name: /Thermal Images/ }).click();

  const health = await request.get(`${apiBaseUrl}/health`);
  const healthBody = await health.json();
  expect(healthBody.database.status).toBe('CONNECTED');
  expect(healthBody.database.persistent).toBe(true);
  expect(Object.values(healthBody.models).every(model => model.status === 'MODEL_UNAVAILABLE')).toBe(true);

  await page.getByRole('button', { name: /Next — Panel Mapping/ }).click();
  const autoRegistrationResponse = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().includes('/registration/auto'));
  await page.getByRole('button', { name: 'Auto-Pair & Align' }).click();
  const autoRegistration = await (await autoRegistrationResponse).json();
  const projectResponse = await request.get(`${apiBaseUrl}/projects/${projectId}`);
  const project = await projectResponse.json();
  firstJobId = project.latestJobId;
  expect(autoRegistration.results).toHaveLength(1);
  expect(autoRegistration.results[0].jobId).toBe(firstJobId);
  // These two real public images are independent captures, not a calibrated pair.
  expect(autoRegistration.results[0].status).toBe('UNREGISTERED');
  let registrations = [];
  await expect.poll(async () => {
    const response = await request.get(`${apiBaseUrl}/projects/${projectId}/registrations?job_id=${firstJobId}`);
    registrations = await response.json();
    return registrations.length;
  }, { timeout: 30_000 }).toBeGreaterThan(0);
  expect(registrations.every(row => !row.jobId || row.jobId === firstJobId)).toBe(true);
  expect(registrations[0].status).toBe('UNREGISTERED');

  await page.getByRole('button', { name: 'Run Mapping & Clustering' }).click();
  await expect(page.getByText(/Model weights unavailable for role 'panel_detection'/)).toBeVisible({ timeout: 30_000 });
  await page.getByRole('button', { name: /Next — Defect Summary/ }).click();
  await page.getByRole('button', { name: /Next — Report Preview/ }).click();
  await page.getByRole('button', { name: 'Save Report' }).click();
  await expect(page.getByText('DRAFT_INCOMPLETE', { exact: true })).toBeVisible();

  const refreshedProject = await (await request.get(`${apiBaseUrl}/projects/${projectId}`)).json();
  expect(refreshedProject.rgbImages).toHaveLength(1);
  expect(refreshedProject.thermalImages).toHaveLength(1);
  expect(firstJobId).toBeTruthy();

  const jobResponse = await request.get(`${apiBaseUrl}/projects/${projectId}/analysis/${firstJobId}`);
  const job = await jobResponse.json();
  expect(job.status).toBe('PARTIALLY_COMPLETED');
  expect(job.images).toHaveLength(2);

  const detectionsResponse = await request.get(`${apiBaseUrl}/projects/${projectId}/detections?job_id=${firstJobId}`);
  const detections = await detectionsResponse.json();
  expect(detections).toHaveLength(2);
  expect(detections.every(row => row.jobId === firstJobId && row.detections.length === 0)).toBe(true);
  expect(detections.every(row => row.status === 'MODEL_UNAVAILABLE')).toBe(true);
  const imagePanels = await (await request.get(`${apiBaseUrl}/projects/${projectId}/panels?job_id=${firstJobId}`)).json();
  expect(imagePanels).toHaveLength(1);
  expect(imagePanels[0].status).toBe('MODEL_UNAVAILABLE');
  expect(imagePanels[0].panels).toHaveLength(0);

  const mappingResponse = await request.get(`${apiBaseUrl}/projects/${projectId}/mapping?job_id=${firstJobId}`);
  const mapping = await mappingResponse.json();
  expect(mapping.jobId).toBe(firstJobId);
  expect(mapping.status).toBe('NO_PANEL_DETECTIONS');
  expect(mapping.panelAggregation.summary.total_panels).toBe(0);
  expect(mapping.panelAggregation.summary.healthy_panels).toBeNull();
  expect(mapping.deduplication.consolidated_findings).toHaveLength(0);
  const report = await (await request.get(`${apiBaseUrl}/projects/${projectId}/report`)).json();
  expect(report.jobId).toBe(firstJobId);
  expect(report.status).toBe('DRAFT_INCOMPLETE');
  expect(report.imageResults).toHaveLength(2);
  expect(report.modelRuns).toHaveLength(3);
  expect(report.modelRuns.every(row => row.jobId === firstJobId && row.status === 'MODEL_UNAVAILABLE')).toBe(true);
  expect(report.findings).toHaveLength(0);

  // A second inspection of the same project must not overwrite job one results.
  const secondAccepted = await request.post(`${apiBaseUrl}/projects/${projectId}/analyze`, {
    headers: { 'Idempotency-Key': 'browser-e2e-second-inspection' },
  });
  expect(secondAccepted.status()).toBe(202);
  const secondJobId = (await secondAccepted.json()).jobId;
  expect(secondJobId).not.toBe(firstJobId);
  const secondJob = await waitForJob(request, projectId, secondJobId);
  expect(secondJob.status).toBe('PARTIALLY_COMPLETED');
  const secondPanels = await (await request.get(`${apiBaseUrl}/projects/${projectId}/panels?job_id=${secondJobId}`)).json();
  const firstPanels = await (await request.get(`${apiBaseUrl}/projects/${projectId}/panels?job_id=${firstJobId}`)).json();
  expect(secondPanels).toHaveLength(1);
  expect(firstPanels).toHaveLength(1);
  expect(secondPanels[0].jobId).toBe(secondJobId);
  expect(firstPanels[0].jobId).toBe(firstJobId);
  const secondMapping = await request.post(`${apiBaseUrl}/projects/${projectId}/mapping/analyze`, { data: { job_id: secondJobId } });
  expect((await secondMapping.json()).jobId).toBe(secondJobId);
  const firstMappingAgain = await (await request.get(`${apiBaseUrl}/projects/${projectId}/mapping?job_id=${firstJobId}`)).json();
  expect(firstMappingAgain.jobId).toBe(firstJobId);
  const secondRegistration = await request.post(`${apiBaseUrl}/projects/${projectId}/registration/auto?job_id=${secondJobId}`, { data: {} });
  expect(secondRegistration.ok()).toBe(true);
  const jobTwoRegs = await (await request.get(`${apiBaseUrl}/projects/${projectId}/registrations?job_id=${secondJobId}`)).json();
  expect(jobTwoRegs.some(row => row.jobId === secondJobId)).toBe(true);
  const secondReportResponse = await request.post(`${apiBaseUrl}/projects/${projectId}/report`, { data: { jobId: secondJobId, title: 'Second inspection' } });
  expect((await secondReportResponse.json()).jobId).toBe(secondJobId);
  const allReports = await (await request.get(`${apiBaseUrl}/reports`)).json();
  expect(new Set(allReports.filter(row => row.projectId === projectId).map(row => row.jobId))).toEqual(new Set([firstJobId, secondJobId]));

  // Reload forces the frontend to retrieve the saved project/report from MongoDB.
  await page.reload();
  await page.getByRole('button', { name: 'Login' }).click();
  await expect(page.getByText(projectName)).toBeVisible();
  await page.getByRole('button', { name: /Open/ }).first().click();
  await page.getByRole('button', { name: 'Continue Workflow' }).click();
  await expect(page.getByText(/Job PARTIALLY_COMPLETED/)).toBeVisible();
  await page.getByRole('button', { name: /Next — Panel Mapping/ }).click();
  await page.getByRole('button', { name: /Next — Defect Summary/ }).click();
  await page.getByRole('button', { name: /Next — Report Preview/ }).click();
  await page.getByRole('button', { name: /Finish — View Reports/ }).click();
  await expect(page.getByText('DRAFT_INCOMPLETE', { exact: true })).toBeVisible();
  browserEvidence.uploadResponses = uploadResponses;
  browserEvidence.database = healthBody.database;
  browserEvidence.modelStates = healthBody.models;
  writeFileSync(testInfo.outputPath('phase13-browser-evidence.json'), JSON.stringify(browserEvidence, null, 2));
});
