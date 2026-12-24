import {Color, Renderer, RendererResult, Vector2} from '@motion-canvas/core';
import project from './project?project';
import type sample from '../sample.json';

type Sample = typeof sample;

Object.assign(window, {
  async renderSample(input: Sample, fail: boolean): Promise<void> {
    project.variables = {sample: input};
    const renderer = new Renderer(project);
    const finished = new Promise<RendererResult>(resolve => renderer.onFinished.subscribe(resolve));
    await renderer.render({
      name: 'vectofable-spike',
      size: new Vector2(input.width, input.height),
      resolutionScale: 1,
      background: new Color('#15222b'),
      colorSpace: 'srgb',
      fps: input.fps,
      range: [0, input.duration - 1 / input.fps],
      exporter: {
        name: fail ? 'vectofable:forced-missing-exporter' : '@motion-canvas/core/image-sequence',
        options: {fileType: 'image/png', groupByScene: false, quality: 1},
      },
    });
    const result = await finished;
    if (result !== RendererResult.Success) {
      throw new Error(`Motion Canvas render failed (${RendererResult[result]})${fail ? ': forced missing exporter' : ''}`);
    }
  },
});
