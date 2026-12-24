import {readFile, readdir} from 'node:fs/promises';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';
import {createServer} from 'vite';
import motionCanvasModule from '@motion-canvas/vite-plugin';

const root = dirname(fileURLToPath(import.meta.url));
const motionCanvas = motionCanvasModule.default ?? motionCanvasModule;
const [input, output] = process.argv.slice(2);
let browser;
let server;
try {
  browser = await chromium.launch({
    headless: true, executablePath: process.env.CHROMIUM_PATH,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage();
  if (input === '--check') {
    const valid = await page.evaluate(() => Boolean(document.createElement('canvas').getContext('webgl2')));
    if (!valid) throw new Error('Chromium could not initialize WebGL 2.');
  } else {
    if (!input || !output) throw new Error('Expected an input JSON file and frame directory.');
    const payload = JSON.parse(await readFile(input, 'utf8'));
    server = await createServer({
      root, configFile: false,
      plugins: [motionCanvas({project: './project.js', output: resolve(output)})],
      server: {host: '127.0.0.1', port: 0},
    });
    await server.listen();
    page.on('pageerror', error => console.error(error.stack));
    page.on('console', message => {
      if (['error', 'warning'].includes(message.type())) console.error(message.text());
    });
    await page.goto('http://127.0.0.1:' + server.httpServer.address().port + '/index.html');
    await page.waitForFunction(() => typeof globalThis.renderComposition === 'function', null, {timeout: 15000});
    await page.evaluate(data => globalThis.renderComposition(data), payload);
    const names = (await readdir(resolve(output, 'frames'))).sort();
    if (names.length !== payload.frames || !names.every((name, i) => name === String(i).padStart(6, '0') + '.png')) {
      throw new Error('Motion Canvas did not export the requested numbered PNG sequence.');
    }
  }
} catch (error) {
  console.error(error.stack);
  process.exitCode = 1;
} finally {
  await Promise.allSettled([browser?.close(), server?.close()]);
}
