// 005 页面验证（SC-006、FR-007、FR-008、US3）。
// 用法（在 protostar_gui/ 下）：node scripts/verify_005_ui.mjs <需求ID> <initial|after-bump>
// 环境变量：ADMIN_PASSWORD。只在 http://127.0.0.1:3000 上验证（登录 cookie 为 SameSite=Strict）。
import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ORIGIN = 'http://127.0.0.1:3000';
const API = 'http://127.0.0.1:8000/api/v1';
const SPEC_REL = 'specs/005-spec-product-metadata/spec.md';

const scriptDir = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(scriptDir, '..', '..');
const shotDir = join(repoRoot, 'docs', 'temp', 'ui-shots');

const [reqId, phase] = process.argv.slice(2);
if (!reqId || !['initial', 'after-bump'].includes(phase)) {
  console.error('usage: node scripts/verify_005_ui.mjs <需求ID> <initial|after-bump>');
  process.exit(1);
}
const password = process.env.ADMIN_PASSWORD;
if (!password) {
  console.error('ERROR: ADMIN_PASSWORD not set');
  process.exit(1);
}

let failures = 0;
function check(name, ok, detail = '') {
  const suffix = detail ? `  [${detail}]` : '';
  if (ok) {
    console.log(`PASS  ${name}${suffix}`);
  } else {
    failures += 1;
    console.log(`FAIL  ${name}${suffix}`);
  }
}

const short = (s) => (s ? s.slice(0, 12) : '');

let browser;
try {
  browser = await chromium.launch();
} catch (err) {
  console.error(`环境依赖不可用：chromium 无法启动: ${err.message}`);
  process.exit(2);
}

try {
  const page = await browser.newPage();

  await page.goto(`${ORIGIN}/login`);
  await page.locator('input[type="password"]').fill(password);
  await page.locator('input').first().fill('admin');
  await Promise.all([
    page.waitForURL((url) => !url.pathname.startsWith('/login')),
    page.locator('button[type="submit"]').click(),
  ]);

  await page.goto(`${ORIGIN}/requirements/${reqId}`);
  await page.getByText('产物版本').first().waitFor({ timeout: 15000 });
  // 等三行产物表格渲染完成（已登记行或「未登记」）
  await page.waitForFunction(
    () => document.body.innerText.includes('未登记') || document.body.innerText.includes('spec'),
    null,
    { timeout: 15000 },
  );

  const snapshot = await page.evaluate(async ({ api, id }) => {
    const res = await fetch(`${api}/artifacts?requirement_id=${id}`, { credentials: 'include' });
    const artifacts = res.ok ? await res.json() : [];
    const rows = Array.from(document.querySelectorAll('tr'))
      .map((tr) => ({
        text: tr.innerText.replace(/\s+/g, ' ').trim(),
        cells: Array.from(tr.querySelectorAll('td,th')).map((c) => c.innerText.replace(/\s+/g, ' ').trim()),
      }));
    return { status: res.status, artifacts, rows, body: document.body.innerText };
  }, { api: API, id: reqId });

  check('API 取产物返回 200', snapshot.status === 200, `status=${snapshot.status}`);
  check('页面不含「需求未找到」', !snapshot.body.includes('需求未找到'));

  const byType = Object.fromEntries(snapshot.artifacts.map((a) => [a.type, a]));
  const rowFor = (type) => snapshot.rows.find((r) => r.cells[0] && r.cells[0].startsWith(type) && r.cells.length > 1);

  for (const type of ['spec', 'plan']) {
    const art = byType[type];
    const row = rowFor(type);
    check(`${type} 行存在且 API 有记录`, Boolean(row && art));
    if (!row || !art) continue;
    const text = row.text;
    const basis = art.input_type ? `${art.input_type} ${short(art.input_sha256)}` : '—';
    check(`${type} 版本一致`, row.cells.includes(String(art.version)), `api=${art.version}`);
    check(`${type} SHA 前 12 位一致`, art.sha256 ? text.includes(short(art.sha256)) : text.includes('—'));
    check(`${type} 作者（updated_by）一致`, text.includes(art.updated_by), art.updated_by);
    check(`${type} 首次登记人（created_by）一致`, text.includes(art.created_by), art.created_by);
    check(`${type} 更新时间（updated_at 原样）一致`, text.includes(art.updated_at), art.updated_at);
    check(`${type} 创建依据一致`, text.includes(basis), basis);
  }

  const tasksRow = snapshot.rows.find((r) => r.cells[0] && r.cells[0].startsWith('tasks'));
  check('tasks 行显示「未登记」', Boolean(tasksRow && tasksRow.text.includes('未登记')) && !byType.tasks);

  const planRow = rowFor('plan');
  const staleMarker = '依据版本已更新';

  if (phase === 'initial') {
    check('plan 行不含「依据版本已更新」', Boolean(planRow) && !planRow.text.includes(staleMarker));

    await page.locator('tr', { hasText: 'spec' }).getByRole('button').first().click();
    await page.locator('pre').first().waitFor({ timeout: 15000 });
    const browserHash = await page.evaluate(async () => {
      const text = document.querySelector('pre').textContent ?? '';
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
      return Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, '0')).join('');
    });
    const diskHash = createHash('sha256').update(readFileSync(join(repoRoot, SPEC_REL))).digest('hex');
    check('spec 原文哈希与磁盘文件一致', browserHash === diskHash, `page=${short(browserHash)} disk=${short(diskHash)}`);
  } else {
    check('plan 行出现「依据版本已更新」', Boolean(planRow) && planRow.text.includes(staleMarker));
    const specVersion = byType.spec ? byType.spec.version : null;
    console.log(`spec 当前版本: ${specVersion}（须比 initial 阶段大 1，由两次输出对照）`);
  }

  mkdirSync(shotDir, { recursive: true });
  const shot = join(shotDir, phase === 'initial' ? '005-initial.png' : '005-after-bump.png');
  await page.screenshot({ path: shot, fullPage: true });
  console.log(`screenshot: ${shot}`);
} catch (err) {
  failures += 1;
  console.log(`FAIL  脚本异常 [${err.message}]`);
} finally {
  await browser.close();
}

if (failures) {
  console.log(`\n${failures} CHECK(S) FAILED`);
  process.exit(1);
}
console.log('\nALL PASS');
