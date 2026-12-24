import {Circle, makeScene2D, Txt} from '@motion-canvas/2d';
import {easeInOutCubic, useScene} from '@motion-canvas/core';

interface Sample {
  duration: number;
  shape: {size: number; fromX: number; toX: number; color: string};
  text: string;
}

export default makeScene2D(function* (view) {
  const {duration, shape, text} = useScene().variables.get<Sample>('sample', {} as Sample)();
  const circle = new Circle({size: shape.size, fill: shape.color, x: shape.fromX, y: 30});
  view.add(circle);
  view.add(new Txt({text, y: -94, fill: '#f8ecd8', fontSize: 36, fontWeight: 600}));
  yield* circle.x(shape.toX, duration, easeInOutCubic);
});
