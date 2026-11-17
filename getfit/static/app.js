"use strict";

const environment = document.getElementById("environment");
function updateEquipment() {
  if (!environment) return;
  const mode = environment.value;
  const home = new Set(["dumbbells", "band", "bench", "pullup"]);
  document.querySelectorAll("[data-gear]").forEach(label => {
    const allowed = mode === "gym" || (mode === "home" && home.has(label.dataset.gear));
    const input = label.querySelector("input");
    label.hidden = !allowed;
    input.disabled = !allowed;
    if (!allowed) input.checked = false;
  });
  document.getElementById("no-equipment-note").hidden = mode !== "bodyweight";
}
if (environment) {
  environment.addEventListener("change", updateEquipment);
  updateEquipment();
}

document.querySelectorAll("form[data-confirm]").forEach(form => {
  form.addEventListener("submit", event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

document.querySelectorAll("form[data-loading]").forEach(form => {
  form.addEventListener("submit", () => {
    document.getElementById("loading").hidden = false;
    form.querySelector("button[type=submit]").disabled = true;
    const started = Date.now();
    setInterval(() => {
      document.getElementById("elapsed").textContent = `Timp scurs: ${Math.floor((Date.now() - started) / 1000)} s`;
    }, 1000);
  });
});

window.addEventListener("pageshow", () => {
  document.getElementById("loading").hidden = true;
  document.querySelectorAll("form[data-loading] button[type=submit]").forEach(button => button.disabled = false);
});

const menu = document.querySelector('.menu-toggle');
menu?.addEventListener('click', () => {
  const expanded = menu.getAttribute('aria-expanded') !== 'true';
  menu.setAttribute('aria-expanded', String(expanded));
  document.getElementById('main-nav').classList.toggle('open', expanded);
});
document.querySelectorAll('.exercise-log').forEach(section => {
  const skip = section.querySelector('[data-skip]');
  const fields = section.querySelector('[data-exercise-fields]');
  skip.addEventListener('change', () => {
    fields.hidden = skip.checked;
    fields.querySelectorAll('input,button').forEach(input => input.disabled = skip.checked);
  });
  section.querySelector('.add-set').addEventListener('click', event => {
    const rows = section.querySelector('.set-rows');
    const next = Number(rows.dataset.next);
    if (next >= 10) return;
    const row = rows.querySelector('.set-row').cloneNode(true);
    row.querySelectorAll('input').forEach(input => {
      input.name = input.name.replace(/set_\d+_\d+_/, `set_${section.dataset.exercise}_${next}_`);
      if (input.type === 'checkbox') input.checked = true;
    });
    row.querySelector('.checkbox span').textContent = `Seria ${next + 1}`;
    rows.append(row);
    rows.dataset.next = String(next + 1);
    if (next === 9) event.currentTarget.disabled = true;
  });
});
