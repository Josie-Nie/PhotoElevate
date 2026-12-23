"use strict";
const $ = id => document.getElementById(id);
const original = $("original"), edited = $("edited");
const light = $("light"), crop = $("crop"), power = $("power");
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
  if (page === "editor" && !source) load(null, false);
}
window.onhashchange = route;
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

let inputBlob, revision = 0, timer, running = false, pending;
const statusLine = $("status");

function display(image, message) {
  edited.width = image.width;
  edited.height = image.height;
  edited.getContext("2d").drawImage(image, 0, 0);
  statusLine.textContent = message + " · " + edited.width + " × " + edited.height;
  $("export").disabled = false;
  mode("Edited");
}

// Keep only the most recent queued adjustment while the GPU is busy.
async function processNext() {
  if (running || !pending) return;
  const {id, params, blob} = pending;
  pending = null;
  running = true;
  try {
    const response = await fetch("/edit?" + params, {
      method: "POST", body: blob, headers: {"X-PhotoElevate": "1"}
    });
    if (!response.ok) throw Error(response.status === 403 ? "Open http://127.0.0.1:8000/" :
      response.status === 404 ? "Restart PhotoElevate Web." : (await response.text()).slice(0,100));
    const result = await createImageBitmap(await response.blob());
    if (id === revision) {
      const [x,y,r,b] = response.headers.get("X-Crop").split(",").map(Number);
      const w = r-x, h = b-y;
      if (clarity === "Enhanced") {
        $("clarityInfo").textContent = result.width === w && result.height === h
          ? "Adaptive sharpening · Native resolution"
          : "Lanczos + sharpening · " + w + " × " + h + " → " + result.width + " × " + result.height;
      }
      if (crop.checked) {
        const percent = Math.round(100*w*h/(original.width*original.height));
        $("decision").textContent = w === original.width && h === original.height
          ? "Original frame kept" : percent + "% of original area retained";
      }
      const note = response.headers.get("X-Decision");
      if (note) $("decision").textContent = note + " · " + $("decision").textContent;
      display(result, response.headers.get("X-Device") + " · " +
        response.headers.get("X-Time-Ms") + " ms");
    }
    result.close();
  } catch (error) {
    if (id === revision) {
      $("decision").textContent = "";
      $("clarityInfo").textContent = "Processing failed.";
      statusLine.textContent = error.message + " Try Auto Optimize again.";
      mode("Original");
    }
  } finally {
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
  power.disabled = !light.checked;
  for (const btn of $("presets").children) btn.disabled = !light.checked;
  for (const btn of $("ratios").children) btn.disabled = !crop.checked;
  const preset = $("presets").children[strengths.indexOf(Number(power.value))];
  select("presets", preset?.textContent);
  select("ratios", ratio);
  select("clarity", clarity);
  $("clarityInfo").textContent = clarity === "Original"
    ? "Keep native detail and resolution." : "Enhancing detail…";
  if (clarity === "Original" && !crop.checked && (!light.checked || !Number(power.value))) {
    display(original, "Original");
    return;
  }
  const params = new URLSearchParams({
    clarity: clarity.toLowerCase(),
    crop: crop.checked ? ratio.toLowerCase() : "off",
    style: creative ? "recompose" : $("style").value, protect: $("protect").checked ? "1" : "0",
    light: light.checked ? "1" : "0", strength: power.value
  });
  $("export").disabled = true;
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
  if (!keepClarity) clarity = "Original";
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
  if ($("composition").value !== "recompose") return defaults(true, true);
  light.checked = crop.checked = true;
  power.value = 80;
  scale(1);
  render();
};
light.onchange = $("composition").onchange = crop.onchange = $("style").onchange = $("protect").onchange = () => render();
power.oninput = () => render(300);
Array.from($("presets").children).forEach((button,i) => {
  button.onclick = () => { power.value = strengths[i]; render(); };
});
for (const button of $("ratios").children)
  button.onclick = () => { ratio = button.textContent; render(); };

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
