import {Renderer, RendererResult, Vector2} from '@motion-canvas/core';
import project from './project?project';
import {prepareModels} from './layer.js';

globalThis.renderComposition = async payload => {
  const {ir, assets, frames} = payload;
  const {width, height, fps, color_space} = ir.project;
  const models = await prepareModels(assets, width, height);
  try {
    project.variables = {composition: {ir, frames, models}};
    const renderer = new Renderer(project);
    const finished = new Promise(resolve => renderer.onFinished.subscribe(resolve));
    await renderer.render({
      name: 'frames', size: new Vector2(width, height), resolutionScale: 1,
      colorSpace: color_space, fps, range: [0, (frames - 1) / fps],
      exporter: {name: '@motion-canvas/core/image-sequence',
                 options: {fileType: 'image/png', groupByScene: false, quality: 1}},
    });
    const result = await finished;
    if (result !== RendererResult.Success) throw new Error('Motion Canvas: ' + RendererResult[result]);
  } finally {
    models.dispose();
  }
};
