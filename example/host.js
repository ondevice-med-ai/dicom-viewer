"use strict";
// Uses the viewer as the real app will. See "Connection with the app" in SPEC.md.
const $ = (id) => document.getElementById(id);
let viewer = null;

async function get(address) {
  const answer = await fetch(address);
  if (!answer.ok) throw new Error(await answer.text());
  return answer;
}

async function loadFrame(sha256, index) {
  const answer = await get(`/api/frame/${sha256}/${index}`);
  return { ...JSON.parse(answer.headers.get("X-Frame")), pixels: await answer.arrayBuffer() };
}

function close() {
  if (viewer) viewer.destroy();
  viewer = null;
  $("send").disabled = $("close").disabled = true;
}

function open(study) {
  close();
  viewer = window.DicomViewer.mount($("viewer"), { study, loadFrame, locale: $("locale").value });
  $("send").disabled = $("close").disabled = false;
}

async function send() {
  const selection = viewer.selection();
  if (!selection) {
    $("log").textContent = "This view is not an original image.";
    return;
  }
  const result = await (await get(`/api/export?selection=${encodeURIComponent(JSON.stringify(selection))}`)).json();
  $("sent").src = `data:image/png;base64,${result.png}`;
  $("log").textContent = JSON.stringify({ selection, description: result.description }, null, 2);
}

async function start() {
  const { studies, skipped } = await (await get("/api/studies")).json();
  for (const study of studies) {
    const button = document.createElement("button");
    button.textContent = [study.date, study.description].filter(Boolean).join(" ") || "Study";
    button.addEventListener("click", () => open(study));
    const item = document.createElement("li");
    item.append(button);
    for (const series of study.series) {
      const instance = series.instances.find((candidate) => candidate.viewable);
      if (!instance) continue;
      const preview = document.createElement("img");
      preview.src = `/api/thumbnail/${instance.sha256}`;
      preview.alt = series.description || series.modality || "";
      item.append(preview);
    }
    $("studies").append(item);
  }
  $("log").textContent = skipped.map(([path, reason]) => `${path}: ${reason}`).join("\n");
}

const report = (error) => { $("log").textContent = String(error); };
$("send").addEventListener("click", () => send().catch(report));
$("close").addEventListener("click", close);
start().catch(report);
