import {makeScene2D, Node} from '@motion-canvas/2d';
import {usePlayback, useScene, waitFor} from '@motion-canvas/core';
import {indexScenes, transform} from './timeline.js';

const themes = {
  editorial_light: {background: '#f4f0e8', text: '#172131', accent: '#a64734'},
  studio_dark: {background: '#111b29', text: '#f2eddf', accent: '#f1a775'},
  chalkboard: {background: '#183631', text: '#f4eed6', accent: '#eac575'},
};

function lines(context, text, limit) {
  return String(text).split('\n').flatMap(line => {
    if (!limit) return [line];
    const result = [''];
    for (const word of line.split(/\s+/)) {
      const previous = result.at(-1);
      const candidate = previous ? previous + ' ' + word : word;
      if (previous && context.measureText(candidate).width > limit) result.push(word);
      else result[result.length - 1] = candidate;
    }
    return result;
  });
}

function text(context, value, {size, weight, color, max_width}) {
  context.font = weight + ' ' + size + 'px "Trebuchet MS", "DejaVu Sans", sans-serif';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.fillStyle = color;
  const rows = lines(context, value, max_width);
  for (let row = 0; row < rows.length; row++) {
    const y = (row - (rows.length - 1) / 2) * size * 1.18;
    if (max_width) context.fillText(rows[row], 0, y, max_width);
    else context.fillText(rows[row], 0, y);
  }
}

class Composition extends Node {
  constructor(input, playback) {
    super({});
    this.input = input;
    this.playback = playback;
    this.scenes = indexScenes(input.ir.scenes);
  }

  draw(context) {
    const {ir: {project, captions}, models} = this.input;
    const {width, height} = project;
    const theme = themes[project.theme];
    const frame = this.playback.frame;
    for (const scene of this.scenes) {
      if (frame < scene.start || frame >= scene.end) continue;
      context.save();
      const local = frame - scene.start;
      if (scene.transition && local < scene.transition.duration_frames) {
        const t = local / scene.transition.duration_frames;
        if (scene.transition.type === 'fade') context.globalAlpha *= t;
        else context.translate((scene.transition.type === 'slide_left' ? 1 : -1) * width * (1 - t), 0);
      }
      context.fillStyle = scene.background ?? project.background ?? theme.background;
      context.fillRect(-width / 2, -height / 2, width, height);
      for (const element of scene.elements) {
        const state = transform(element, scene.events[element.id] ?? [], local, width, height);
        if (state.opacity === 0) continue;
        const p = element.props;
        context.save();
        context.globalAlpha *= state.opacity;
        context.translate(state.position[0] + state.offset[0], state.position[1] + state.offset[1]);
        context.rotate(state.rotation * Math.PI / 180);
        if (element.type === 'model.3d') {
          models.draw(context, element, state);
        } else {
          context.scale(state.scale, state.scale);
          context.fillStyle = p.fill ?? theme.accent;
          context.beginPath();
          switch (element.type) {
            case 'shape.circle':
              context.arc(0, 0, p.radius, 0, Math.PI * 2);
              context.fill();
              break;
            case 'shape.rect':
              context.roundRect(-p.width / 2, -p.height / 2, p.width, p.height, p.radius ?? 0);
              context.fill();
              break;
            case 'text':
              text(context, p.text, {size: p.size ?? 42, weight: p.weight ?? 500, color: p.color ?? theme.text, max_width: p.max_width});
              break;
            default: throw new Error('Unsupported visual component: ' + element.type);
          }
        }
        context.restore();
      }
      context.restore();
    }
    const caption = captions.findLast(cue => cue.start_frame <= frame && frame < cue.end_frame);
    if (caption) {
      context.save();
      const size = Math.max(12, Math.round(height * 0.033));
      const max = width * (1 - 2 * project.safe_margins);
      context.font = '500 ' + size + 'px sans-serif';
      const rows = lines(context, caption.text, max - size);
      const box = rows.length * size * 1.22 + size * 0.65;
      context.translate(0, height * (0.5 - project.safe_margins) - box / 2);
      context.fillStyle = '#121923e8';
      context.beginPath();
      context.roundRect(-max / 2, -box / 2, max, box, size * 0.25);
      context.fill();
      text(context, caption.text, {size, weight: 500, color: '#ffffff', max_width: max - size});
      context.restore();
    }
  }
}

export default makeScene2D(function* (view) {
  const input = useScene().variables.get('composition', null)();
  view.add(new Composition(input, usePlayback()));
  yield* waitFor(input.frames / input.ir.project.fps);
});
