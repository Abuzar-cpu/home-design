/* --------------------------------------------------------- screen effects */
// The Blender stills look real mostly because of bounced light; this fakes the two parts the eye notices most:
// - ambient occlusion: soft contact shadows in corners, where walls meet the ceiling and under furniture;
// - glow: light from lamps and pendants spills a little around them at night.
// To find what is brighter than white, the scene is drawn without tone mapping into a half-float buffer, then the same
// ACES curve three.js uses is applied here. Materials that skip tone mapping (sky, labels, stair strips) get the curve
// undone in their shader, so they look as before. Needs WebGL 2; otherwise the page renders exactly as before.
// tour.fx(false) turns it off (for before/after shots).
const FX = { ok: false, on: false, ao: 1, bloom: .22, lamp: 3, n: 16, rad: .5 };
const fxU = { inv: { value: 0 }, exp: { value: 1 }, mi: { value: new THREE.Matrix3() }, mo: { value: new THREE.Matrix3() } };
// three.js ACES matrices (column-major, from tonemapping_pars_fragment); their inverses undo the curve
fxU.mi.value.fromArray([.59719, .076, .0284, .35458, .90834, .13383, .04823, .01566, .83777]).invert();
fxU.mo.value.fromArray([1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602]).invert();
const FX_UNTONE = `uniform float fxInv, fxExp; uniform mat3 fxMi, fxMo;
vec3 fxUnTone(vec3 c) {   // inverse of ACESFilmicToneMapping, so the final pass gives back c
  vec3 y = clamp(fxMo * c, 0., 1.01), A = 1. - .983729 * y, B = .0245786 - .432951 * y, C = -(.000090537 + .238081 * y);
  return max(fxMi * ((-B + sqrt(max(B * B - 4. * A * C, 0.))) / (2. * A)) * .6 / fxExp, 0.);
}
`;
const fxDone = new WeakSet();     // not userData: the glTF export would write it into the file
function fxPatch(m) {
  if (fxDone.has(m)) return; fxDone.add(m);
  if (m.depthTest === false) m.depthWrite = false;     // drawn on top (labels, marker): keep them out of the depth the shading reads
  if (m.toneMapped !== false) return;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = function (sh, r) {
    prev.call(this, sh, r); Object.assign(sh.uniforms, { fxInv: fxU.inv, fxExp: fxU.exp, fxMi: fxU.mi, fxMo: fxU.mo });
    sh.fragmentShader = FX_UNTONE + sh.fragmentShader.replace('#include <fog_fragment>', '#include <fog_fragment>\n\tif (fxInv > .5) gl_FragColor.rgb = fxUnTone(gl_FragColor.rgb);');
  };
  m.customProgramCacheKey = () => 'fx-untone'; m.needsUpdate = true;
}

const fxVS = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const fxMat = (fs, u, extra) => new THREE.ShaderMaterial(Object.assign({ uniforms: u, vertexShader: fxVS, fragmentShader: fs, depthTest: false, depthWrite: false, toneMapped: false }, extra));
const fxQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), fxScene = new THREE.Scene(), fxCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
fxQuad.frustumCulled = false; fxScene.add(fxQuad);
const fxPos = `uniform sampler2D tD; uniform mat4 pInv; uniform vec2 dpx;
vec3 pos(vec2 uv) { uv = (floor(uv / dpx) + .5) * dpx; vec4 c = pInv * vec4(uv * 2. - 1., texture2D(tD, uv).x * 2. - 1., 1.); return c.xyz / c.w; }
`;
const fxAOMat = fxMat(fxPos + `uniform vec2 px; uniform float projS, rad, n; varying vec2 vUv;
void main() {
  if (texture2D(tD, vUv).x >= .99999) { gl_FragColor = vec4(1.); return; }   // sky
  vec3 p = pos(vUv), l = pos(vUv - vec2(dpx.x, 0.)), r = pos(vUv + vec2(dpx.x, 0.)), b = pos(vUv - vec2(0., dpx.y)), t = pos(vUv + vec2(0., dpx.y));
  vec3 dx = abs(r.z - p.z) < abs(p.z - l.z) ? r - p : p - l, dy = abs(t.z - p.z) < abs(p.z - b.z) ? t - p : p - b, nrm = normalize(cross(dx, dy));
  float rp = min(rad * projS / -p.z, 90.);                                   // search radius in AO pixels
  if (rp < 1.5) { gl_FragColor = vec4(1.); return; }
  float a0 = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.2832, sum = 0.;   // interleaved gradient noise: blurs away cleanly
  for (int i = 0; i < 16; i++) {
    if (float(i) >= n) break;
    float f = (float(i) + .5) / n, a = a0 + float(i) * 2.39996;
    vec3 v = pos(clamp(vUv + vec2(cos(a), sin(a)) * f * rp * px, dpx, 1. - dpx)) - p;
    float d = length(v) + 1e-4;
    sum += max(dot(v / d, nrm) - .12, 0.) * clamp(1. - d / rad, 0., 1.);  // occluders above the surface, fading with distance
  }
  gl_FragColor = vec4(vec3(pow(clamp(1. - 4. * sum / n, 0., 1.), 1.6)), 1.);
}`, { tD: { value: null }, pInv: { value: new THREE.Matrix4() }, px: { value: new THREE.Vector2() }, dpx: { value: new THREE.Vector2() }, projS: { value: 1 }, rad: { value: FX.rad }, n: { value: FX.n } });
const fxBlurMat = fxMat(`#include <packing>
uniform sampler2D tA, tD; uniform vec2 dir; uniform float near, far; varying vec2 vUv;
float lz(vec2 uv) { return -perspectiveDepthToViewZ(texture2D(tD, uv).x, near, far); }
void main() {     // depth-aware blur, so shading doesn't leak across object edges
  float z0 = lz(vUv), s = 0., w = 0.;
  for (int i = -6; i <= 6; i++) {
    vec2 uv = vUv + dir * float(i); float k = exp(-float(i * i) / 18.) / (1. + 400. * pow(abs(lz(uv) - z0) / z0, 2.));
    s += texture2D(tA, uv).r * k; w += k;
  }
  gl_FragColor = vec4(vec3(s / w), 1.);
}`, { tA: { value: null }, tD: { value: null }, dir: { value: new THREE.Vector2() }, near: { value: .05 }, far: { value: 500 } });
const fxBrightMat = fxMat(`uniform sampler2D tC; uniform vec2 px; uniform float ex; varying vec2 vUv;
vec3 tap(vec2 o) { vec3 c = texture2D(tC, vUv + o * px).rgb * ex / .6; float m = max(c.r, max(c.g, c.b)), k = clamp((m - 7.) / 5., 0., 1.); return min(c, vec3(14.)) * k * k; }   // capped, so tiny sun glints don't flare
void main() { gl_FragColor = vec4((tap(vec2(-.5)) + tap(vec2(.5)) + tap(vec2(-.5, .5)) + tap(vec2(.5, -.5))) * .25, 1.); }`,
  { tC: { value: null }, px: { value: new THREE.Vector2() }, ex: { value: 1 } });
const fxDownMat = fxMat(`uniform sampler2D tC; uniform vec2 px; varying vec2 vUv;
void main() { gl_FragColor = (texture2D(tC, vUv + px * vec2(-1.)) + texture2D(tC, vUv + px) + texture2D(tC, vUv + px * vec2(-1., 1.)) + texture2D(tC, vUv + px * vec2(1., -1.))) * .25; }`,
  { tC: { value: null }, px: { value: new THREE.Vector2() } });
const fxUpMat = fxMat(`uniform sampler2D tC; uniform vec2 px; varying vec2 vUv;
void main() { vec4 s = texture2D(tC, vUv) * 4.;   // tent filter, added onto the next bigger level
  s += (texture2D(tC, vUv + px * vec2(1., 0.)) + texture2D(tC, vUv - px * vec2(1., 0.)) + texture2D(tC, vUv + px * vec2(0., 1.)) + texture2D(tC, vUv - px * vec2(0., 1.))) * 2.;
  s += texture2D(tC, vUv + px) + texture2D(tC, vUv - px) + texture2D(tC, vUv + px * vec2(1., -1.)) + texture2D(tC, vUv + px * vec2(-1., 1.));
  gl_FragColor = vec4(s.rgb / 16., 1.); }`, { tC: { value: null }, px: { value: new THREE.Vector2() } }, { blending: THREE.AdditiveBlending });
const fxOutMat = fxMat(`#include <packing>
uniform sampler2D tC, tA, tB, tD; uniform float ex, aoK, bK, dbg; varying vec2 vUv;
vec3 rrt(vec3 v) { vec3 a = v * (v + .0245786) - .000090537, b = v * (.983729 * v + .432951) + .238081; return a / b; }
vec3 aces(vec3 c) {       // same as three.js ACESFilmicToneMapping
  const mat3 I = mat3(vec3(.59719, .076, .0284), vec3(.35458, .90834, .13383), vec3(.04823, .01566, .83777));
  const mat3 O = mat3(vec3(1.60475, -.10208, -.00327), vec3(-.53108, 1.10813, -.07276), vec3(-.07367, -.00605, 1.07602));
  return clamp(O * rrt(I * (c * ex / .6)), 0., 1.);
}
vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
void main() {
  vec3 c = texture2D(tC, vUv).rgb * mix(1., texture2D(tA, vUv).r, aoK) + texture2D(tB, vUv).rgb * bK;
  if (dbg > .5) { gl_FragColor = dbg > 1.5 ? vec4(vec3(fract(-perspectiveDepthToViewZ(texture2D(tD, vUv).x, .05, 500.))), 1.) : vec4(texture2D(tA, vUv).rrr, 1.); return; }
  gl_FragColor = vec4(srgb(aces(c)) + (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5) / 255., 1.);
}`, { tC: { value: null }, tA: { value: null }, tB: { value: null }, tD: { value: null }, ex: { value: 1 }, aoK: { value: FX.ao }, bK: { value: FX.bloom }, dbg: { value: 0 } });

let fxRT = null, fxAO = [], fxB = [];
const fxSz = new THREE.Vector2(), fxW = { w: 0, h: 0 };
function fxTarget(w, h, o) { return new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), Object.assign({ depthBuffer: false, type: THREE.HalfFloatType }, o)); }
function fxSize() {
  renderer.getDrawingBufferSize(fxSz); const w = fxSz.x, h = fxSz.y; if (w === fxW.w && h === fxW.h) return; fxW.w = w; fxW.h = h;
  if (fxRT) { fxRT.depthTexture.dispose(); fxRT.dispose(); fxAO.forEach(t => t.dispose()); fxB.forEach(t => t.dispose()); }
  fxRT = fxTarget(w, h, { depthBuffer: true, samples: 4 }); fxRT.depthTexture = new THREE.DepthTexture(w, h, THREE.FloatType);
  const aw = Math.ceil(w / 2), ah = Math.ceil(h / 2); fxAO = [0, 1].map(() => fxTarget(aw, ah, { type: THREE.UnsignedByteType }));
  fxB = [2, 4, 8, 16].map(d => fxTarget(Math.ceil(w / d), Math.ceil(h / d)));
}
function fxPass(mat, target) { fxQuad.material = mat; renderer.setRenderTarget(target); renderer.render(fxScene, fxCam); }
function fxSetOn(on, opt) {
  if (opt) Object.assign(FX, opt);
  FX.ok = FX.ok || (renderer.capabilities.isWebGL2 && !!renderer.extensions.get('EXT_color_buffer_float'));
  FX.on = !!on && FX.ok; fxU.inv.value = FX.on ? 1 : 0;
  if (FX.on) scene.traverse(o => { if (o.material) [].concat(o.material).forEach(fxPatch); });
  renderer.toneMapping = FX.on ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping;
  return FX.on;
}
function fxRender() {
  if (!FX.on) { renderer.render(scene, camera); return; }
  fxSize(); const ex = renderer.toneMappingExposure; fxU.exp.value = ex;
  const g = M.glow.emissiveIntensity, l = M.led.emissiveIntensity; M.glow.emissiveIntensity *= FX.lamp; M.led.emissiveIntensity *= FX.lamp;
  renderer.setRenderTarget(fxRT); renderer.render(scene, camera);
  M.glow.emissiveIntensity = g; M.led.emissiveIntensity = l;
  const D = fxRT.depthTexture, a = fxAO[0], u = fxAOMat.uniforms;
  if (FX.ao > 0) {
    u.tD.value = D; u.pInv.value.copy(camera.projectionMatrixInverse); u.px.value.set(1 / a.width, 1 / a.height); u.dpx.value.set(1 / fxRT.width, 1 / fxRT.height);
    u.projS.value = camera.projectionMatrix.elements[5] * .5 * a.height; u.rad.value = FX.rad; u.n.value = FX.n;
    fxPass(fxAOMat, fxAO[0]);
    const bu = fxBlurMat.uniforms; bu.tD.value = D; bu.near.value = camera.near; bu.far.value = camera.far;
    bu.tA.value = fxAO[0].texture; bu.dir.value.set(1 / a.width, 0); fxPass(fxBlurMat, fxAO[1]);
    bu.tA.value = fxAO[1].texture; bu.dir.value.set(0, 1 / a.height); fxPass(fxBlurMat, fxAO[0]);
  }
  if (FX.bloom > 0) {
    fxBrightMat.uniforms.tC.value = fxRT.texture; fxBrightMat.uniforms.px.value.set(1 / fxRT.width, 1 / fxRT.height); fxBrightMat.uniforms.ex.value = ex; fxPass(fxBrightMat, fxB[0]);
    for (let i = 1; i < fxB.length; i++) { fxDownMat.uniforms.tC.value = fxB[i - 1].texture; fxDownMat.uniforms.px.value.set(1 / fxB[i - 1].width, 1 / fxB[i - 1].height); fxPass(fxDownMat, fxB[i]); }
    renderer.autoClear = false;
    for (let i = fxB.length - 1; i > 0; i--) { fxUpMat.uniforms.tC.value = fxB[i].texture; fxUpMat.uniforms.px.value.set(1 / fxB[i].width, 1 / fxB[i].height); fxPass(fxUpMat, fxB[i - 1]); }
    renderer.autoClear = true;
  }
  const o = fxOutMat.uniforms; o.tC.value = fxRT.texture; o.tA.value = fxAO[0].texture; o.tB.value = fxB[0].texture; o.ex.value = ex; o.aoK.value = FX.ao; o.bK.value = FX.bloom; o.tD.value = D; o.dbg.value = FX.dbg || 0;
  fxPass(fxOutMat, null);
}
