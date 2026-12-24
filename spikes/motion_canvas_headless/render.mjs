import {spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';
import {chromium} from 'playwright';
import {createServer} from 'vite';
import motionCanvasModule from '@motion-canvas/vite-plugin';

const root = dirname(fileURLToPath(import.meta.url));
const motionCanvas = motionCanvasModule.default ?? motionCanvasModule;

function loadSample(input) {
  const sample = JSON.parse(readFileSync(input, 'utf8'));
  const {width, height, fps, duration, shape, text} = sample;
  if (![width, height].every(n => Number.isInteger(n) && n >= 64 && n <= 1920 && n % 2 === 0) ||
      !Number.isInteger(fps) || fps < 12 || fps > 60 ||
      !Number.isFinite(duration) || duration < 2 || duration > 5 ||
      !Number.isInteger(duration * fps) ||
      typeof text !== 'string' || !text.trim() || text.length > 80 ||
      !shape || ![shape.size, shape.fromX, shape.toX].every(Number.isFinite) ||
      shape.size <= 0 || shape.fromX === shape.toX || !/^#[\da-f]{6}$/i.test(shape.color)) {
    throw new Error('Invalid spike scene: expected even dimensions, a 2–5 second timeline, a colored moving circle and text.');
  }
  return sample;
}

function run(command, args) {
  const child = spawnSync(command, args, {encoding: 'utf8', timeout: 60_000, windowsHide: true});
  if (child.error || child.status !== 0) {
    throw new Error(`${command} failed: ${child.error?.message ?? child.stderr.trim()}`);
  }
  return child.stdout;
}

export function inspect(video) {
  return JSON.parse(run(process.env.FFPROBE ?? 'ffprobe', [
    '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video,
  ]));
}

async function render(input, target, fail) {
  const sample = loadSample(input);
  if (existsSync(target)) throw new Error(`Output already exists: ${target}`);
  mkdirSync(dirname(target), {recursive: true});
  const staging = mkdtempSync(join(dirname(target), '.vectofable-spike-'));
  let server;
  let browser;
  const deadline = new AbortController();
  try {
    server = await createServer({
      root,
      configFile: false,
      plugins: [motionCanvas({project: './src/project.ts', output: staging})],
      server: {host: '127.0.0.1', port: 0},
    });
    await server.listen();
    browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_PATH});
    const page = await browser.newPage();
    page.on('pageerror', error => console.error(`Browser: ${error.message}`));
    page.on('console', message => {
      if (message.type() === 'error') console.error(`Browser: ${message.text()}`);
    });
    await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/index.html`);
    await page.waitForFunction(() => typeof window.renderSample === 'function', null, {timeout: 15_000});
    await Promise.race([
      page.evaluate(({sample, fail}) => window.renderSample(sample, fail), {sample, fail}),
      delay(45_000, undefined, {signal: deadline.signal}).then(() => { throw new Error('Motion Canvas render timed out.'); }),
    ]);

    const frames = join(staging, 'vectofable-spike');
    const names = existsSync(frames) ? readdirSync(frames).filter(name => name.endsWith('.png')).sort() : [];
    const expected = Array.from({length: sample.duration * sample.fps}, (_, i) => `${String(i).padStart(6, '0')}.png`);
    if (names.join() !== expected.join()) {
      throw new Error(`Expected ${expected.length} consecutive PNG frames, found ${names.length}: ${names.slice(0, 3).join(', ')}`);
    }
    const video = join(staging, 'sample.mp4');
    run(process.env.FFMPEG ?? 'ffmpeg', [
      '-hide_banner', '-loglevel', 'error', '-framerate', String(sample.fps), '-i', join(frames, '%06d.png'),
      '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', video,
    ]);
    const {streams, format} = inspect(video);
    const [stream] = streams;
    if (streams.length !== 1 || stream.codec_name !== 'h264' ||
        stream.width !== sample.width || stream.height !== sample.height ||
        stream.avg_frame_rate !== `${sample.fps}/1` || Number(stream.nb_frames) !== expected.length ||
        !Number.isFinite(Number(format.duration)) || Math.abs(Number(format.duration) - sample.duration) > 1 / sample.fps) {
      throw new Error('FFprobe reported unexpected MP4 metadata.');
    }
    await browser.close();
    browser = undefined;
    await server.close();
    server = undefined;
    if (existsSync(target)) throw new Error(`Output already exists: ${target}`);
    renameSync(staging, target);
    console.log(`${join(target, 'sample.mp4')} (${expected.length} frames, ${sample.width}x${sample.height}, ${sample.fps} fps, ${format.duration}s)`);
  } finally {
    deadline.abort();
    await Promise.allSettled([browser?.close(), server?.close()]);
    if (existsSync(staging)) rmSync(staging, {recursive: true});
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [input, target, option, ...extra] = process.argv.slice(2);
  try {
    if (!input || !target || (option && option !== '--force-failure') || extra.length) {
      throw new Error('Usage: node render.mjs SCENE.json NEW_OUTPUT_DIRECTORY [--force-failure]');
    }
    await render(resolve(input), resolve(target), option === '--force-failure');
  } catch (error) {
    console.error(`Render failed: ${error.message}`);
    process.exitCode = 1;
  }
}
