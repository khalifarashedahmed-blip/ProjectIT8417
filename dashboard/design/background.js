// Animated contour lines (like a height map) behind every page.
// The graphics card draws it with WebGL: a small program (the shader) picks the colour of each pixel.
const VERTEX = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform vec2 size; uniform float time; uniform float pixel;
uniform vec3 stops[5]; uniform int count; uniform int direction; uniform bool flip; uniform float brightness; uniform int lines;
out vec4 color;

// Smooth random heights
vec3 hash(vec3 p) {
  p = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6)));
  return -1.0 + 2.0 * fract(sin(p) * 43758.5453);
}
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  #define C(a) dot(hash(i + a), f - a)
  return mix(mix(mix(C(vec3(0,0,0)), C(vec3(1,0,0)), u.x), mix(C(vec3(0,1,0)), C(vec3(1,1,0)), u.x), u.y),
             mix(mix(C(vec3(0,0,1)), C(vec3(1,0,1)), u.x), mix(C(vec3(0,1,1)), C(vec3(1,1,1)), u.x), u.y), u.z);
}
float line(float h, float width) {              // 1 on a contour line, 0 away from it
  float d = abs(fract(h - 0.5) - 0.5) / fwidth(h);
  return 1.0 - smoothstep(width, width + 1.0, d);
}
void main() {
  vec2 uv = gl_FragCoord.xy / size.y;            // for the lines: same scale in both directions
  vec2 at = vec2(gl_FragCoord.x / size.x, 1.0 - gl_FragCoord.y / size.y);   // 0,0 is the top left corner
  float t = time * 0.035;
  vec2 bend = vec2(noise(vec3(uv * 1.3, t)), noise(vec3(uv * 1.3 + 7.0, t)));
  float height = noise(vec3(uv * 1.7 + bend * 0.7, t)) + 0.35 * noise(vec3(uv * 4.0, t * 1.4));

  // How far along the gradient this pixel is, from 0 (first colour) to 1 (last colour)
  float along = at.y + bend.y * 0.05;                                        // top to bottom
  if (direction == 1) along = at.x + bend.x * 0.05;                          // left to right
  if (direction == 2) along = (at.x + at.y) * 0.5 + bend.x * 0.06;           // diagonal
  if (direction == 3) along = length((at - 0.5) * vec2(size.x / size.y, 1.0)) * 1.15 + bend.x * 0.06;   // circle
  if (direction == 4) along = 0.5 + noise(vec3(uv * 0.75 + bend * 0.3, t * 1.5)) * 1.3;                 // flowing
  along = clamp(flip ? 1.0 - along : along, 0.0, 1.0) * float(count - 1);
  int i = min(int(along), max(count - 2, 0));
  vec3 c = count == 1 ? stops[0] : mix(stops[i], stops[i + 1], smoothstep(0.0, 1.0, along - float(i)));
  c *= brightness;

  float ink = line(height * 15.0, 0.25 * pixel) * 0.13 + line(height * 3.0, 0.75 * pixel) * 0.27;
  if (lines == 0) c = mix(c, vec3(1.0), ink);              // lighter lines
  if (lines == 1) c = mix(c, c * 0.2, ink * 1.6);          // darker lines
  color = vec4(c, 1.0);
}`;

let update = () => {};                          // start() replaces this once the background is running

function start(design) {
  const canvas = document.createElement("canvas");
  canvas.id = "topo-background";
  canvas.setAttribute("aria-hidden", "true");
  document.body.prepend(canvas);
  const gl = canvas.getContext("webgl2", { antialias: false, powerPreference: "low-power" });
  if (!gl) return;                              // very old browser: the page stays plain dark purple

  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return console.warn("Background:", gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(gl.getAttribLocation(program, "p"), 2, gl.FLOAT, false, 0, 0);
  const uniform = (name) => gl.getUniformLocation(program, name);
  const [size, time, pixel] = ["size", "time", "pixel"].map(uniform);

  const scale = Math.min(window.devicePixelRatio || 1, 1.25);
  let clock = 40, last = 0;

  function draw() {
    const w = Math.round(innerWidth * scale), h = Math.round(innerHeight * scale);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
    gl.uniform2f(size, w, h);
    gl.uniform1f(time, clock);
    gl.uniform1f(pixel, scale);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  let playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  function frame(now) {
    if (!playing) return;
    requestAnimationFrame(frame);               // the browser stops this by itself in a hidden tab
    if (now - last < 32) return;                // about 30 pictures a second is enough for slow movement
    clock += Math.min(now - last, 100) / 1000;
    last = now;
    draw();
  }
  addEventListener("resize", draw);

  // Anyone who finds the movement distracting can stop it
  const button = document.createElement("button");
  button.id = "topo-toggle";
  const label = () => { button.textContent = playing ? "Pause background" : "Play background"; };
  button.onclick = () => { playing = !playing; label(); if (playing) requestAnimationFrame(frame); };
  label();
  document.body.append(button);

  update = (d) => {
    gl.uniform3fv(uniform("stops"), d.colors.flat());
    gl.uniform1i(uniform("count"), d.colors.length);
    gl.uniform1i(uniform("direction"), d.direction);
    gl.uniform1i(uniform("flip"), d.flip ? 1 : 0);
    gl.uniform1f(uniform("brightness"), d.brightness);
    gl.uniform1i(uniform("lines"), d.lines);
    draw();
  };
  update(design);
  requestAnimationFrame(frame);
}

export default function ({ data }) {
  // Streamlit calls this again when a colour changes. The background starts once, then only gets new colours.
  if (document.getElementById("topo-background")) update(data); else start(data);
}
