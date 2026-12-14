import { execFileSync, spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const gui = fileURLToPath(new URL('..', import.meta.url));
const branch = execFileSync('git', ['branch', '--show-current'], { cwd: gui, encoding: 'utf8' }).trim();
const args = process.argv.slice(2);
const feature = args.length === 1 && args[0] === '--spec';
const spec = /^feature\/(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*$/.exec(branch);
if ((args.length && !feature) || process.env.PORT !== undefined) {
  throw new Error('端口由分支决定，请移除额外参数和 PORT。');
}
if (feature ? !spec || process.env.npm_lifecycle_event !== 'dev:spec'
            : branch !== 'dev' || process.env.npm_lifecycle_event !== 'dev') {
  throw new Error('dev 仅使用 npm run dev，feature/NNN-slug 仅使用 npm run dev:spec。');
}
const port = feature ? 3100 + Number(spec[1]) : 3000;
const require = createRequire(import.meta.url);
const manifest = require.resolve('next/package.json');
if (feature) {
  const origin = process.env.PROTOSTAR_BACKEND_ORIGIN;
  const backend = URL.canParse(origin) ? new URL(origin) : null;
  if (!backend || backend.origin !== origin || !['http:', 'https:'].includes(backend.protocol) ||
      !['127.0.0.1', 'localhost', '[::1]'].includes(backend.hostname) ||
      !backend.port || ['0', '8000', '3000', String(port)].includes(backend.port)) {
    throw new Error('请显式指定独立的本机 PROTOSTAR_BACKEND_ORIGIN（含端口，不可用默认 API 端口 8000 或前端端口）。');
  }
  // Next.js 还会从开发环境文件加载公开变量，不能只检查启动命令的环境。
  const { loadEnvConfig, resetEnv } = createRequire(manifest)('@next/env');
  loadEnvConfig(gui, true);
  if (process.env.NEXT_PUBLIC_SERVER_URL !== undefined) {
    throw new Error('功能分支通过同源代理使用独立 API，请移除 NEXT_PUBLIC_SERVER_URL。');
  }
  resetEnv();
}
const cli = resolve(dirname(manifest), require(manifest).bin.next);
const next = spawn(process.execPath, [cli, 'dev', '--hostname', '127.0.0.1', '--port', String(port)], {
  cwd: gui, stdio: 'inherit', shell: false,
});
next.on('exit', code => { process.exitCode = code ?? 1; });
