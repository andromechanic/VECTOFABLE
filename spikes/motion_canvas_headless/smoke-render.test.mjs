import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {inspect} from './render.mjs';

const runner = fileURLToPath(new URL('./render.mjs', import.meta.url));
const sample = fileURLToPath(new URL('./sample.json', import.meta.url));

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), 'vectofable-測試 '));
  t.after(() => rmSync(dir, {recursive: true, maxRetries: 4, retryDelay: 150}));
  const output = join(dir, 'render output');
  const invoke = (path, ...options) => spawnSync(process.execPath, [runner, path, output, ...options], {
    encoding: 'utf8', timeout: 90_000, windowsHide: true,
  });
  return {dir, output, invoke};
}

test('renders 48 distinct-in-motion numbered PNGs and a valid two-second MP4', t => {
  const {output, invoke} = fixture(t);
  const result = invoke(sample);
  assert.equal(result.status, 0, result.error?.message ?? result.stderr);
  const frames = join(output, 'vectofable-spike');
  assert.equal(readdirSync(frames).length, 48);
  const first = readFileSync(join(frames, '000000.png'));
  const last = readFileSync(join(frames, '000047.png'));
  assert.equal(first.readUInt32BE(16), 640);
  assert.equal(first.readUInt32BE(20), 360);
  assert.notDeepEqual(first, last);
  const {streams: [stream], format} = inspect(join(output, 'sample.mp4'));
  assert.equal(stream.codec_name, 'h264');
  assert.equal(stream.avg_frame_rate, '24/1');
  assert.equal(Number(stream.nb_frames), 48);
  assert.equal(Number(format.duration), 2);
});

test('reports Motion Canvas failure without leaving a success artifact', t => {
  const {dir, output, invoke} = fixture(t);
  const result = invoke(sample, '--force-failure');
  assert.equal(result.status, 1, result.error?.message ?? result.stderr);
  assert.match(result.stderr, /Motion Canvas render failed.*forced missing exporter/);
  assert.equal(existsSync(output), false);
  assert.deepEqual(readdirSync(dir), []);
});

test('rejects invalid scene data before rendering', t => {
  const {dir, output, invoke} = fixture(t);
  const invalid = join(dir, 'invalid.json');
  writeFileSync(invalid, '{"duration":-1}');
  const result = invoke(invalid);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /Invalid spike scene/);
  assert.equal(existsSync(output), false);
});
