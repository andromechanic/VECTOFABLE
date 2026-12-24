import {
  easeInCubic, easeOutCubic, easeInOutCubic, easeOutBack, easeOutElastic, easeOutBounce,
} from '@motion-canvas/core';

const easing = {
  linear: t => t,
  'ease-in': easeInCubic,
  'ease-out': easeOutCubic,
  'ease-in-out': easeInOutCubic,
  cubic: easeInOutCubic,
  back: easeOutBack,
  elastic: easeOutElastic,
  bounce: easeOutBounce,
  spring: easeOutElastic,
};
const interpolate = (a, b, t) => Array.isArray(a)
  ? a.map((value, index) => value + (b[index] - value) * t)
  : a + (b - a) * t;

export function transform(element, events, frame, width, height) {
  const state = {
    ...element.transform, opacity: 1, offset: [0, 0],
    modelPosition: element.props.position, modelRotation: element.props.rotation,
    camera: [22, 15, 1], light: 2.6,
  };
  const visible = events.find(event => ['enter', 'exit', 'fade_in', 'fade_out'].includes(event.action));
  if (visible?.action === 'enter' || visible?.action === 'fade_in') state.opacity = 0;
  for (const {action, start_frame: start, duration_frames: duration, easing: curve, args} of events) {
    if (frame < start) break;
    const t = frame >= start + duration ? 1 : easing[curve]((frame - start) / duration);
    const offsets = {left: [-width, 0], right: [width, 0], top: [0, -height], bottom: [0, height]};
    switch (action) {
      case 'enter':
        state.offset = interpolate(offsets[args.direction], [0, 0], t);
        state.opacity = t;
        break;
      case 'exit':
        state.offset = interpolate([0, 0], offsets[args.direction], t);
        state.opacity = 1 - t;
        break;
      case 'fade_in': state.opacity = t; state.offset = [0, 0]; break;
      case 'fade_out': state.opacity = 1 - t; break;
      case 'move_to': state.position = interpolate(state.position, args.position, t); break;
      case 'scale': state.scale = interpolate(state.scale, args.value, t); break;
      case 'rotate': state.rotation = interpolate(state.rotation, args.value, t); break;
      case 'move_3d': state.modelPosition = interpolate(state.modelPosition, args.value, t); break;
      case 'rotate_3d': state.modelRotation = interpolate(state.modelRotation, args.value, t); break;
      case 'camera_3d': state.camera = interpolate(state.camera, args.value, t); break;
      case 'light_3d': state.light = interpolate(state.light, args.value, t); break;
      default: throw new Error('Unsupported render action: ' + action);
    }
  }
  state.opacity = Math.min(1, Math.max(0, state.opacity));
  return state;
}

export function indexScenes(scenes) {
  let end = 0;
  return scenes.map(scene => {
    const start = end - (scene.transition?.duration_frames ?? 0);
    end = start + scene.duration_frames;
    const elements = [...scene.elements].sort((a, b) => a.z_index - b.z_index);
    const events = Object.groupBy([...scene.events].sort((a, b) => a.start_frame - b.start_frame), event => event.target);
    return {...scene, start, end, elements, events};
  });
}
