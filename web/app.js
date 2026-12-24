"use strict";
const $ = id => document.getElementById(id);
const original = $("original"), edited = $("edited");
const light = $("light"), crop = $("crop"), power = $("power");
const lookHints = {
  natural: "Adapt light, color and detail to the scene.",
  vivid: "Boost muted colors and midtone contrast.",
  cinematic: "Cool shadows, warm highlights and softer whites.",
  portrait: "Warm midtones and soften local contrast.",
  landscape: "Deepen texture and cool the midtones.",
  night: "Lift shadows and soften bright lights."
};
const strengths = [40, 80, 100];
let clarity = "Original";
let ratio = "Auto", zoom = 1, source, request = 0;

function route() {
  const page = location.hash === "#/editor" ? "editor" : "home";
  document.querySelectorAll("main").forEach(el => el.hidden = el.id !== page);
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#/" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  document.body.classList.toggle("dark", page === "editor");
  document.title = "PhotoElevate · " + page[0].toUpperCase() + page.slice(1);
  window.scrollTo(0, 0);
  if (page !== "editor" && dialog.open) dialog.close();
  if (page === "editor" && !source) load(null, false);
}
window.onhashchange = route;
$("split").oninput = e => e.target.parentElement.style.setProperty("--split", e.target.value + "%");

function select(group, value) {
  for (const button of $(group).children)
    button.setAttribute("aria-pressed", button.textContent === value);
}
// Crop coordinates are always in oriented source pixels, before clarity scaling.
let currentBox, aiBox, manual = null, view = "Edited";
const fullBox = () => [0,0,original.width,original.height];
const comparison = $("comparison");
$("wipe").oninput = e => comparison.style.setProperty("--split",e.target.value+"%");

function fitInside(panel, parent, w, h) {
  const scale = Math.min(parent.clientWidth/w,parent.clientHeight/h);
  panel.style.width = w*scale+"px";
  panel.style.height = h*scale+"px";
}
function fitComparison() {
  if (!comparison.hidden) fitInside(comparison,$("photos"),edited.width,edited.height);
}
new ResizeObserver(fitComparison).observe($("photos"));
function mode(name) {
  view = name;
  select("modes",name);
  const pair = name === "Side by side";
  original.hidden = !pair && name !== "Original";
  edited.hidden = !pair && name !== "Edited";
  $("photos").classList.toggle("pair",pair);
  comparison.hidden = name !== "Compare";
  if (!comparison.hidden && currentBox) {
    const [x,y,r,b] = currentBox;
    for (const [canvas,image,box] of [
      [$("beforeView"),original,[x,y,r-x,b-y]],
      [$("afterView"),edited,[0,0,edited.width,edited.height]]
    ]) {
      canvas.width = box[2];
      canvas.height = box[3];
      canvas.getContext("2d").drawImage(image,...box,0,0,canvas.width,canvas.height);
    }
    fitComparison();
  } else {
    $("beforeView").width = $("afterView").width = 1;
  }
}

const dialog = $("cropDialog"), paper = $("paper"), frame = $("frame");
let draft, drag, locked;
const clamp = (v,lo,hi) => Math.max(lo,Math.min(hi,v));
function paintFrame() {
  const [x,y,r,b] = draft;
  Object.assign(frame.style,{
    left:100*x/original.width+"%", top:100*y/original.height+"%",
    width:100*(r-x)/original.width+"%", height:100*(b-y)/original.height+"%"
  });
  frame.classList.toggle("grid",$("grid").checked);
  $("dimensions").textContent = (r-x)+" × "+(b-y);
}
function startFrame(box, lock) {
  draft = box.slice();
  $("lock").checked = lock;
  locked = (draft[2]-draft[0])/(draft[3]-draft[1]);
  paintFrame();
}
function fitPaper() {
  if (dialog.open) fitInside(paper,$("workspace"),original.width,original.height);
}
new ResizeObserver(fitPaper).observe($("workspace"));
$("adjust").onclick = () => {
  const proof = $("proof"), k = Math.min(1,1800/Math.max(original.width,original.height));
  proof.width = Math.round(original.width*k);
  proof.height = Math.round(original.height*k);
  proof.getContext("2d").drawImage(original,0,0,proof.width,proof.height);
  dialog.showModal();
  fitPaper();
  startFrame(currentBox,ratio !== "Auto");
  frame.focus();
};
$("grid").onchange = paintFrame;
$("lock").onchange = () => startFrame(draft,$("lock").checked);
$("full").onclick = () => startFrame(fullBox(),false);
$("restore").onclick = () => startFrame(aiBox,ratio !== "Auto");
$("cancelCrop").onclick = () => dialog.close();
dialog.onclose = () => { drag = null; $("proof").width = 1; };
$("applyCrop").onclick = () => {
  manual = draft.every((v,i)=>v===aiBox[i]) ? null : draft.slice();
  dialog.close();
  scale(1);
  render();
};
function moveFrame([x,y,r,b],dx,dy) {
  dx = clamp(dx,-x,original.width-r);
  dy = clamp(dy,-y,original.height-b);
  draft = [x+dx,y+dy,r+dx,b+dy];
  paintFrame();
}
frame.onkeydown = e => {
  const shift = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if (!shift) return;
  e.preventDefault();
  moveFrame(draft,...shift.map(v=>v*(e.shiftKey?10:1)));
};
frame.onpointerdown = e => {
  if (drag || e.button!==0) return;
  frame.setPointerCapture(e.pointerId);
  drag = {id:e.pointerId,dir:e.target.dataset.dir,x:e.clientX,y:e.clientY,box:draft};
};
frame.onlostpointercapture = () => drag = null;
frame.onpointermove = e => {
  if (!drag || drag.id!==e.pointerId) return;
  const rect = paper.getBoundingClientRect();
  const dx = Math.round((e.clientX-drag.x)*original.width/rect.width);
  const dy = Math.round((e.clientY-drag.y)*original.height/rect.height);
  if (!drag.dir) return moveFrame(drag.box,dx,dy);
  const [x,y,r,b] = drag.box;
  const west = drag.dir.includes("w"), north = drag.dir.includes("n");
  const ax = west?r:x, ay = north?b:y;
  const maxW = west?ax:original.width-ax, maxH = north?ay:original.height-ay;
  const minW = Math.min(r-x,Math.max(8,Math.ceil(46*original.width/rect.width)));
  const minH = Math.min(b-y,Math.max(8,Math.ceil(46*original.height/rect.height)));
  let w = clamp(r-x+(west?-dx:dx),minW,maxW);
  let h = clamp(b-y+(north?-dy:dy),minH,maxH);
  if ($("lock").checked) {
    const desired = Math.abs(dx)>Math.abs(dy)*locked ? w/locked : h;
    const size = clamp(desired,Math.max(minH,minW/locked),Math.min(maxH,maxW/locked));
    const [a,bUnit] = ratio.split(":").map(Number);
    if (bUnit && Math.abs(locked-a/bUnit)<1e-9) {
      const units = clamp(Math.round(size/bUnit),
        Math.ceil(Math.max(minW/a,minH/bUnit)),Math.floor(Math.min(maxW/a,maxH/bUnit)));
      w = units*a;
      h = units*bUnit;
    } else {
      w = Math.min(maxW,Math.round(size*locked));
      h = Math.min(maxH,Math.round(size));
    }
  }
  draft = [west?ax-w:ax,north?ay-h:ay,west?ax:ax+w,north?ay:ay+h];
  paintFrame();
};
function scale(value) {
  zoom = Math.max(.5, Math.min(4, value));
  $("photos").style.width = $("photos").style.height = zoom * 100 + "%";
  $("fit").textContent = zoom === 1 ? "Fit" : zoom * 100 + "%";
}
$("minus").onclick = () => scale(zoom - .25);
$("plus").onclick = () => scale(zoom + .25);
$("fit").onclick = () => scale(1);
for (const button of $("modes").children) button.onclick = () => mode(button.textContent);

let inputBlob, revision = 0, timer, running = false, pending;
const statusLine = $("status");

function display(image, message, box=fullBox()) {
  currentBox = box;
  if (!manual) aiBox = box;
  $("adjust").disabled = false;
  edited.width = image.width;
  edited.height = image.height;
  edited.getContext("2d").drawImage(image, 0, 0);
  statusLine.textContent = message + " · " + edited.width + " × " + edited.height;
  $("export").disabled = false;
  mode(view==="Compare" || view==="Side by side" ? view : "Edited");
}

// Keep only the most recent queued adjustment while the GPU is busy.
async function processNext() {
  if (running || !pending) return;
  const {id, params, blob} = pending;
  pending = null;
  running = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120000);
  try {
    const response = await fetch("/edit?" + params, {
      method: "POST", signal: controller.signal, body: blob, headers: {"X-PhotoElevate": "1",
        ...(manual ? {"X-Manual-Crop":manual.join(",")} : {})}
    });
    if (!response.ok) throw Error(response.status === 403 ? "Open http://127.0.0.1:8000/" :
      response.status === 404 ? "Restart PhotoElevate Web." : (await response.text()).slice(0,100));
    const output = await response.blob();
    if (id !== revision) return;
    const result = await createImageBitmap(output);
    if (id === revision) {
      const [x,y,r,b] = response.headers.get("X-Crop").split(",").map(Number);
      const w = r-x, h = b-y;
      if (clarity === "Enhanced") {
        $("clarityInfo").textContent = result.width === w && result.height === h
          ? "Adaptive sharpening · Native resolution"
          : "Lanczos + sharpening · " + w + " × " + h + " → " + result.width + " × " + result.height;
      }
      if (crop.checked || manual) {
        const percent = Math.round(100*w*h/(original.width*original.height));
        $("decision").textContent = w === original.width && h === original.height
          ? "Original frame kept" : percent + "% of original area retained";
      }
      const note = response.headers.get("X-Decision");
      if (note) $("decision").textContent = note + " · " + $("decision").textContent;
      display(result, response.headers.get("X-Device") + " · " +
        response.headers.get("X-Time-Ms") + " ms",[x,y,r,b]);
    }
    result.close();
  } catch (error) {
    if (id === revision) {
      $("decision").textContent = "";
      $("clarityInfo").textContent = "Processing failed.";
      statusLine.textContent = error.name === "AbortError"
        ? "Processing timed out. Try a smaller photo."
        : error instanceof TypeError
          ? "Cannot reach PhotoElevate. Check that the local server is running."
          : error.message;
      mode("Original");
    }
  } finally {
    clearTimeout(timeout);
    running = false;
    processNext();
  }
}

function render(delay = 0) {
  if (!source) return;
  const id = ++revision;
  clearTimeout(timer);
  pending = null;
  $("amount").value = power.value + "%";
  const creative = $("composition").value === "recompose";
  $("styleRow").hidden = creative;
  $("composition").disabled = $("protect").disabled = !crop.checked;
  $("decision").textContent = crop.checked ? "Evaluating composition…" : "Cropping off";
  $("look").disabled = power.disabled = !light.checked;
  $("lookHint").textContent = lookHints[$("look").value];
  for (const btn of $("presets").children) btn.disabled = !light.checked;
  for (const btn of $("ratios").children) btn.disabled = !crop.checked;
  const preset = $("presets").children[strengths.indexOf(Number(power.value))];
  select("presets", preset?.textContent);
  select("ratios", manual ? "" : ratio);
  select("clarity", clarity);
  $("clarityInfo").textContent = clarity === "Original"
    ? "Keep native detail and resolution." : "Enhancing detail…";
  if (!manual && clarity === "Original" && !crop.checked && (!light.checked || !Number(power.value))) {
    display(original, "Original");
    return;
  }
  const params = new URLSearchParams({
    look: $("look").value, clarity: clarity.toLowerCase(),
    crop: crop.checked ? ratio.toLowerCase() : "off",
    style: creative ? "recompose" : $("style").value, protect: $("protect").checked ? "1" : "0",
    light: light.checked ? "1" : "0", strength: power.value
  });
  $("adjust").disabled = $("export").disabled = true;
  statusLine.textContent = "Processing locally…";
  timer = setTimeout(() => {
    pending = {id, params, blob: inputBlob};
    processNext();
  }, delay);
}

for (const button of $("clarity").children) {
  button.onclick = () => {
    if (clarity === button.textContent) return;
    clarity = button.textContent;
    render();
  };
}

function defaults(enabled, keepClarity = false) {
  manual = null;
  view = "Edited";
  if (!keepClarity) { clarity = "Original"; $("look").value = "natural"; }
  light.checked = crop.checked = enabled;
  power.value = 80;
  ratio = "Auto";
  $("composition").value = "smart";
  $("style").value = "conservative";
  $("protect").checked = true;
  scale(1);
  render();
}
$("reset").onclick = $("undo").onclick = () => defaults(false);
$("optimize").onclick = () => {
  if (!manual && $("composition").value !== "recompose") return defaults(true, true);
  light.checked = crop.checked = true;
  power.value = 80;
  scale(1);
  render();
};
light.onchange = $("look").onchange = () => render();
$("composition").onchange = crop.onchange = $("style").onchange = $("protect").onchange = () => {
  manual = null;
  render();
};
power.oninput = () => render(300);
Array.from($("presets").children).forEach((button,i) => {
  button.onclick = () => { power.value = strengths[i]; render(); };
});
for (const button of $("ratios").children)
  button.onclick = () => { ratio = button.textContent; manual = null; render(); };

async function load(file, openEditor = true) {
  if (file && !["image/png","image/jpeg","image/webp"].includes(file.type))
    return alert("Choose a PNG, JPEG or WebP photo.");
  if (file && file.size > 48*1024*1024) return alert("Choose a file under 48 MiB.");
  const ticket = ++request;
  let image;
  try {
    const blob = file || await (await fetch("/alpine.png")).blob();
    image = await createImageBitmap(blob);
    if (ticket !== request) return;
    const w = image.width, h = image.height;
    if (w*h > 25000000 || Math.max(w,h) > 12000 || Math.min(w,h) < 32)
      return alert("Use 32–12,000 pixels per side and up to 25 MP.");
    if (dialog.open) dialog.close();
    manual = null;
    view = "Edited";
    $("wipe").value = 50;
    comparison.style.setProperty("--split","50%");
    inputBlob = blob;
    original.width = w;
    original.height = h;
    original.getContext("2d").drawImage(image, 0, 0);
    source = file?.name || "alpine.png";
    $("filename").textContent = source;
    $("filename").title = w + " × " + h;
    display(original, "Original");
    defaults(true);
    if (openEditor) location.hash = "/editor";
  } catch {
    if (ticket !== request) return;
    alert("Could not open this image. Try another file.");
  } finally {
    image?.close();
  }
}
$("sample").onclick = () => load(null);
$("upload").onclick = $("replace").onclick = () => $("file").click();
$("file").onchange = e => {
  if (e.target.files.length) load(e.target.files[0]);
  e.target.value = "";
};
window.ondragover = e => e.preventDefault();
window.ondrop = e => {
  e.preventDefault();
  if (e.dataTransfer.files.length) load(e.dataTransfer.files[0]);
};
$("export").onclick = () => {
  if (!source) return;
  const link = document.createElement("a");
  link.download = source.replace(/\.[^.]+$/, "") + "-PhotoElevate.png";
  edited.toBlob(blob => {
    if (!blob) return alert("Could not export this image.");
    link.href = URL.createObjectURL(blob);
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  });
};
$("export").disabled = true;
route();
