"use strict";
const storageKey = "thermal-readings-v1";
const zones = ["Recepción", "Almacenamiento", "Despacho"];
const colors = ["#91e7d6", "#bda0ff", "#ffbb9b"];
const $ = id => document.getElementById(id);
let readings;
try {
  const saved = localStorage.getItem(storageKey);
  readings = saved ? JSON.parse(saved) : [];
  if (!Array.isArray(readings) || !readings.every(r => r && zones.includes(r.zone) && Number.isFinite(r.temperature) && Number.isFinite(Date.parse(r.date)))) throw new Error("Formato de historial inválido");
} catch (error) {
  $("error").hidden = false;
  $("error").textContent = `No se pudo cargar el historial: ${error.message}. No se guardarán nuevas lecturas.`;
  $("form").querySelector("button").disabled = true;
  readings = [];
}
const status = value => value >= 25 ? "ALERTA" : "NORMAL";
const format = value => value.toLocaleString("es-PE", {minimumFractionDigits: 1, maximumFractionDigits: 2});
const visible = () => readings.filter(r => (!$("only-alerts").checked || status(r.temperature) === "ALERTA") && (!$("filter-zone").value || r.zone === $("filter-zone").value));

function render() {
  $("total").textContent = readings.length;
  $("alerts").textContent = readings.filter(r => status(r.temperature) === "ALERTA").length;
  const last = readings[readings.length - 1];
  $("last-temp").textContent = last ? `${format(last.temperature)} °C` : "—";
  $("last-zone").textContent = last ? last.zone : "Sin lecturas todavía";
  zones.forEach((zone, index) => {
    const reading = [...readings].reverse().find(r => r.zone === zone);
    $(`zone-${index}`).textContent = reading ? `${format(reading.temperature)} °C` : "Sin lectura";
    const state = $(`zone-state-${index}`);
    state.replaceChildren();
    if (reading) {
      const label = document.createElement("b");
      label.className = status(reading.temperature) === "ALERTA" ? "zone-alert" : "zone-normal";
      label.textContent = status(reading.temperature);
      const date = document.createElement("time");
      date.dateTime = reading.date;
      date.textContent = new Date(reading.date).toLocaleString("es-PE");
      state.append(label, date);
    } else {
      state.textContent = "—";
    }
  });
  const filtered = visible();
  $("count").textContent = `${filtered.length} ${filtered.length === 1 ? "registro" : "registros"}`;
  $("history").replaceChildren();
  [...filtered].reverse().forEach(r => {
    const row = document.createElement("tr");
    [new Date(r.date).toLocaleString("es-PE"), r.zone, `${format(r.temperature)} °C`].forEach(value => {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.appendChild(cell);
    });
    const cell = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `status ${status(r.temperature) === "ALERTA" ? "alert" : "normal"}`;
    badge.textContent = status(r.temperature);
    cell.appendChild(badge);
    row.appendChild(cell);
    $("history").appendChild(row);
  });
  $("empty").hidden = filtered.length !== 0;
  $("empty").textContent = readings.length ? "No hay lecturas que coincidan con los filtros." : "Aún no hay lecturas para mostrar.";
  drawChart();
}

function drawChart() {
  const canvas = $("chart"), ctx = canvas.getContext("2d");
  const width = canvas.clientWidth, height = canvas.clientHeight, ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio; canvas.height = height * ratio;
  ctx.scale(ratio, ratio);
  const pad = {left: 44, right: 12, top: 16, bottom: 28};
  const points = readings.slice(-20);
  $("chart-empty").hidden = points.length > 0;
  const values = points.map(r => r.temperature).concat([25]);
  const min = Math.min(20, ...values) - 1, max = Math.max(30, ...values) + 1;
  const y = t => pad.top + (max - t) / (max - min) * (height - pad.top - pad.bottom);
  ctx.font = "11px sans-serif"; ctx.fillStyle = "#8c879f"; ctx.strokeStyle = "#ffffff12";
  for (let i = 0; i <= 4; i++) {
    const v = min + (max - min) * i / 4, py = y(v);
    ctx.beginPath(); ctx.moveTo(pad.left, py); ctx.lineTo(width - pad.right, py); ctx.stroke();
    ctx.fillText(v.toFixed(1), 0, py + 4);
  }
  ctx.setLineDash([5, 5]); ctx.strokeStyle = "#ed8e9b90";
  ctx.beginPath(); ctx.moveTo(pad.left, y(25)); ctx.lineTo(width - pad.right, y(25)); ctx.stroke(); ctx.setLineDash([]);
  zones.forEach((zone, index) => {
    ctx.strokeStyle = colors[index]; ctx.fillStyle = colors[index]; ctx.lineWidth = 2;
    let started = false;
    ctx.beginPath();
    points.forEach((r, i) => {
      if (r.zone !== zone) return;
      const x = pad.left + (points.length === 1 ? .5 : i / (points.length - 1)) * (width - pad.left - pad.right);
      if (started) ctx.lineTo(x, y(r.temperature)); else { ctx.moveTo(x, y(r.temperature)); started = true; }
    });
    ctx.stroke();
    points.forEach((r, i) => {
      if (r.zone !== zone) return;
      const x = pad.left + (points.length === 1 ? .5 : i / (points.length - 1)) * (width - pad.left - pad.right);
      ctx.beginPath(); ctx.arc(x, y(r.temperature), 4, 0, 2 * Math.PI); ctx.fill();
    });
  });
}

$("form").addEventListener("submit", async event => {
  event.preventDefault();
  const raw = $("temperature").value.trim(), temperature = Number(raw.replace(",", "."));
  if (!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$/.test(raw) || !Number.isFinite(temperature)) {
    $("error").textContent = "Ingresa una temperatura válida."; $("error").hidden = false; $("temperature").focus(); return;
  }
  const zone = $("zone").value;
  const next = [...readings, {zone, temperature, date: new Date().toISOString()}];
  try { localStorage.setItem(storageKey, JSON.stringify(next)); }
  catch (error) { $("error").textContent = `No se pudo guardar la lectura: ${error.message}`; $("error").hidden = false; return; }
  readings = next; $("error").hidden = true; $("temperature").value = ""; render();
  const image = $("model-image"), message = $("model-message");
  image.hidden = true;
  image.removeAttribute("src");
  if (location.protocol === "file:") {
    message.textContent = "Lectura guardada. Para generar el panel de Python, inicia servidor.py y abre http://127.0.0.1:8765/ en el navegador.";
    return;
  }
  const button = $("form").querySelector("button");
  button.disabled = true;
  message.textContent = "Generando el panel con Python...";
  try {
    const response = await fetch("/api/panel", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({zone, temperature})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Error HTTP ${response.status}`);
    if (!Number.isFinite(result.score) || !["NORMAL", "ALERTA"].includes(result.model_state) || typeof result.image !== "string" || !result.image) {
      throw new Error("Respuesta inválida del servidor.");
    }
    image.src = `data:image/png;base64,${result.image}`;
    image.alt = `Panel OpenCV para ${zone}, ${format(temperature)} °C: modelo ${result.model_state}, puntaje ${result.score.toFixed(4)}.`;
    image.hidden = false;
    message.textContent = `Modelo: ${result.model_state} (${result.score.toFixed(4)}). Regla desde 25,0 °C: ${status(temperature)}.`;
  } catch (error) {
    message.textContent = `Lectura guardada, pero no se pudo generar el panel: ${error.message}. Comprueba que servidor.py esté ejecutándose.`;
  } finally {
    button.disabled = false;
  }
});
$("only-alerts").addEventListener("change", render);
$("filter-zone").addEventListener("change", render);
$("export").addEventListener("click", () => {
  const rows = [["Fecha y hora", "Zona", "Temperatura (°C)", "Estado"], ...visible().map(r => [new Date(r.date).toLocaleString("es-PE"), r.zone, r.temperature, status(r.temperature)])];
  const csv = rows.map(row => row.map(v => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\ufeff", csv], {type: "text/csv;charset=utf-8"}));
  const link = document.createElement("a"); link.href = url; link.download = "historial_temperatura.csv"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
window.addEventListener("resize", drawChart);
render();
