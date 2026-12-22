"use strict";
const $ = id => document.getElementById(id);
const original = $("original"), edited = $("edited");
const light = $("light"), crop = $("crop"), power = $("power");
const strengths = [40, 80, 100];
let ratio = "Auto", zoom = 1, source, request = 0;

function route() {
  const page = ["editor", "technology"].includes(location.hash.slice(2))
    ? location.hash.slice(2) : "home";
  document.querySelectorAll("main").forEach(el => el.hidden = el.id !== page);
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#/" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  document.body.classList.toggle("dark", page === "editor");
  document.title = "PhotoElevate · " + page[0].toUpperCase() + page.slice(1);
  window.scrollTo(0, 0);
}
window.onhashchange = route;
route();
$("split").oninput = e => e.target.parentElement.style.setProperty("--split", e.target.value + "%");

function select(group, value) {
  for (const button of $(group).children)
    button.setAttribute("aria-pressed", button.textContent === value);
}
function mode(name) {
  select("modes", name);
  original.hidden = name === "Edited";
  edited.hidden = name === "Original";
  $("photos").classList.toggle("compare", name === "Compare");
}
function scale(value) {
  zoom = Math.max(.5, Math.min(4, value));
  $("photos").style.width = $("photos").style.height = zoom * 100 + "%";
  $("fit").textContent = zoom === 1 ? "Fit" : zoom * 100 + "%";
}
$("minus").onclick = () => scale(zoom - .25);
$("plus").onclick = () => scale(zoom + .25);
$("fit").onclick = () => scale(1);
for (const button of $("modes").children) button.onclick = () => mode(button.textContent);

// Only browser-native filters and centered aspect ratios in the preview.
function render() {
  if (!source) return;
  const w = original.width, h = original.height;
  const [a,b] = ratio.split(":").map(Number);
  const r = crop.checked && b ? a/b : w/h;
  const width = Math.max(1, Math.round(Math.min(w, h*r)));
  const height = Math.max(1, Math.round(Math.min(h, w/r)));
  edited.width = width;
  edited.height = height;
  const ctx = edited.getContext("2d");
  const v = light.checked ? power.value/100 : 0;
  const filter = "brightness(" + (1+.09*v) + ") saturate(" + (1+.24*v) + ")";
  if (v) ctx.filter = filter;
  ctx.drawImage(original, Math.floor((w-width)/2), Math.floor((h-height)/2),
    width, height, 0, 0, width, height);
  $("amount").value = power.value + "%";
  power.disabled = !light.checked;
  for (const btn of $("presets").children) btn.disabled = !light.checked;
  for (const btn of $("ratios").children) btn.disabled = !crop.checked;
  const preset = $("presets").children[strengths.indexOf(Number(power.value))];
  select("presets", preset?.textContent);
  select("ratios", ratio);
  mode("Edited");
}
function defaults(enabled) {
  light.checked = crop.checked = enabled;
  power.value = 80;
  ratio = "Auto";
  scale(1);
  render();
}
$("reset").onclick = $("undo").onclick = () => defaults(false);
$("optimize").onclick = () => defaults(true);
light.onchange = crop.onchange = render;
let frame;
power.oninput = () => {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(render);
};
Array.from($("presets").children).forEach((button,i) => {
  button.onclick = () => { power.value = strengths[i]; render(); };
});
for (const button of $("ratios").children)
  button.onclick = () => { ratio = button.textContent; render(); };

async function load(file, openEditor = true) {
  if (file && !["image/png","image/jpeg","image/webp"].includes(file.type))
    return alert("Choose a PNG, JPEG or WebP photo.");
  const ticket = ++request;
  const url = file ? URL.createObjectURL(file) : "alpine.png";
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    if (ticket !== request) return;
    const w = image.naturalWidth, h = image.naturalHeight;
    if (w*h > 25000000 || Math.max(w,h) > 12000)
      return alert("Preview limit: 25 MP and 12,000 pixels per side.");
    original.width = w;
    original.height = h;
    original.getContext("2d").drawImage(image, 0, 0);
    source = file?.name || "alpine.png";
    $("filename").textContent = source;
    $("filename").title = w + " × " + h;
    defaults(true);
    if (openEditor) location.hash = "/editor";
  } catch {
    alert("Could not open this image. Try another file.");
  } finally {
    if (file) URL.revokeObjectURL(url);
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
  link.download = source.replace(/\.[^.]+$/, "") + "-preview.png";
  edited.toBlob(blob => {
    if (!blob) return alert("Could not export this preview.");
    link.href = URL.createObjectURL(blob);
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  });
};
load(null, false);
