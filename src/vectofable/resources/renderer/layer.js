import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const rad = THREE.MathUtils.degToRad;

export async function prepareModels(assets, width, height) {
  const instances = new Map();
  if (!Object.keys(assets).length) return {instances, dispose() {}};

  const renderer = new THREE.WebGLRenderer({alpha: true, antialias: true, preserveDrawingBuffer: true});
  renderer.setSize(width, height, false);
  renderer.setClearColor(0, 0);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const manager = new THREE.LoadingManager();
  manager.setURLModifier(url => {
    if (!url.startsWith('blob:') && !url.startsWith('data:')) throw new Error('Model references an external resource.');
    return url;
  });
  const loader = new GLTFLoader(manager);
  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();

  function dispose() {
    geometries.forEach(geometry => geometry.dispose());
    materials.forEach(material => material.dispose());
    textures.forEach(texture => texture.dispose());
    renderer.dispose();
    renderer.forceContextLoss();
  }

  try {
    for (const [id, encoded] of Object.entries(assets)) {
      try {
        const data = Uint8Array.fromBase64(encoded);
        const {scene} = await loader.parseAsync(data.buffer, '');
        scene.traverse(object => {
          if (object.geometry) geometries.add(object.geometry);
          for (const material of [object.material].flat().filter(Boolean)) {
            materials.add(material);
            for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
          }
        });
        const bounds = new THREE.Box3().setFromObject(scene);
        const sphere = bounds.getBoundingSphere(new THREE.Sphere());
        if (bounds.isEmpty() || !Number.isFinite(sphere.radius) || sphere.radius <= 0) {
          throw new Error('Missing finite renderable geometry.');
        }
        instances.set(id, {scene, sphere});
      } catch (error) {
        throw new Error('Renderer could not import 3D asset ' + id + ': ' + error.message, {cause: error});
      }
    }
  } catch (error) {
    dispose();
    throw error;
  }

  const stage = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, width / height, 0.05, 100);
  const light = new THREE.DirectionalLight(0xfff0dc, 2.6);
  light.position.set(3, 4, 5);
  const fill = new THREE.DirectionalLight(0x8fb8fc, 1.3);
  fill.position.set(-5, 1, -2);
  stage.add(light, fill, new THREE.HemisphereLight(0xdcebff, 0x695567, 2));
  const models = new Map();

  function draw(context, element, state) {
    if (!models.has(element.id)) {
      const asset = instances.get(element.asset);
      if (!asset) throw new Error('Missing imported 3D model ' + element.asset);
      const centered = new THREE.Group();
      const object = asset.scene.clone();
      const normalization = 1.55 / asset.sphere.radius;
      centered.add(object);
      object.position.sub(asset.sphere.center);
      const model = new THREE.Group();
      centered.scale.setScalar(normalization);
      model.add(centered);
      models.set(element.id, model);
    }
    const model = models.get(element.id);
    model.position.set(...state.modelPosition);
    model.rotation.set(...state.modelRotation.map(rad));
    model.scale.setScalar(Math.max(0.001, state.scale));
    const [azimuth, elevation, zoom] = state.camera;
    const distance = 7.2;
    camera.position.setFromSphericalCoords(distance, rad(90 - elevation), rad(azimuth));
    camera.lookAt(0, 0, 0);
    camera.zoom = zoom;
    camera.updateProjectionMatrix();
    light.intensity = state.light;
    stage.add(model);
    renderer.render(stage, camera);
    stage.remove(model);
    context.drawImage(renderer.domElement, -width / 2, -height / 2);
  }
  return {instances, draw, dispose};
}
