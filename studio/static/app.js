const $ = (id) => document.getElementById(id);
const fmtSeconds = (ns) => ns == null ? '—' : `${(ns / 1e9).toFixed(1)}s`;
const safeText = (value) => String(value ?? '');

async function request(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.detail || payload.error || `Request failed (${response.status})`);
  return payload;
}
function setHealth(online, message) {
  const el = $('health'); el.classList.toggle('offline', !online);
  el.lastElementChild.textContent = message;
}
async function loadModels() {
  const select = $('model');
  try {
    const data = await request('/api/models');
    const models = data.models || [];
    select.replaceChildren();
    if (!models.length) select.add(new Option('No models installed', ''));
    for (const model of models) select.add(new Option(model.name, model.name));
    setHealth(true, `Ollama connected · ${models.length} model${models.length === 1 ? '' : 's'}`);
  } catch (error) {
    select.replaceChildren(new Option('Ollama unavailable', ''));
    setHealth(false, 'Ollama unavailable · start Ollama and refresh');
  }
}
function showRun(run) {
  $('empty-state').classList.add('hidden'); $('error-box').classList.add('hidden');
  $('result-content').classList.remove('hidden'); $('result-icon').textContent = '✓';
  $('result-title').textContent = `${run.model} · Run #${run.id}`;
  const metrics = [
    ['Total time', fmtSeconds(run.total_duration_ns)], ['Prompt tokens', run.prompt_eval_count ?? '—'],
    ['Output tokens', run.eval_count ?? '—'], ['Token rate', run.eval_count && run.eval_duration_ns ? `${(run.eval_count / (run.eval_duration_ns / 1e9)).toFixed(1)}/s` : '—']
  ];
  $('metrics').replaceChildren(...metrics.map(([label, value]) => {
    const box = document.createElement('div'); box.className = 'metric';
    const b = document.createElement('b'); b.textContent = value;
    const span = document.createElement('span'); span.textContent = label;
    box.append(b, span); return box;
  }));
  $('response').textContent = safeText(run.response) || '(The model returned an empty response.)';
  $('saved-prompt').textContent = safeText(run.prompt);
}
function addHistory(runs) {
  const list = $('history'); list.replaceChildren();
  if (!runs.length) { const empty = document.createElement('div'); empty.className = 'history-empty'; empty.textContent = 'Past runs from this machine will be listed here.'; list.append(empty); return; }
  for (const run of runs) {
    const row = document.createElement('button'); row.type = 'button'; row.className = 'history-item';
    const id = document.createElement('span'); id.className = 'history-id'; id.textContent = `#${run.id}`;
    const center = document.createElement('span');
    const prompt = document.createElement('span'); prompt.className = 'history-prompt'; prompt.textContent = run.prompt;
    const model = document.createElement('span'); model.className = 'history-model'; model.textContent = run.model;
    center.append(prompt, model);
    const stats = document.createElement('span'); stats.className = 'history-stats';
    stats.textContent = `${fmtSeconds(run.total_duration_ns)} · ${run.eval_count ?? '—'} output tokens`;
    row.append(id, center, stats); row.addEventListener('click', () => showRun(run)); list.append(row);
  }
}
async function loadHistory() {
  try { const data = await request('/api/runs'); addHistory(data.runs); }
  catch { /* A later refresh will retry. */ }
}
async function startRun(event) {
  event.preventDefault();
  const button = $('run-button'); button.disabled = true; button.firstElementChild.textContent = 'Model is running…';
  $('error-box').classList.add('hidden'); $('result-content').classList.add('hidden'); $('empty-state').classList.remove('hidden');
  $('result-title').textContent = 'Waiting for model response';
  try {
    const run = await request('/api/runs', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({model: $('model').value, prompt: $('prompt').value, output_limit: Number($('output-limit').value)})});
    showRun(run); await loadHistory();
  } catch (error) {
    $('empty-state').classList.add('hidden'); $('result-title').textContent = 'Run could not complete';
    const box = $('error-box'); box.textContent = error.message; box.classList.remove('hidden');
  } finally { button.disabled = false; button.firstElementChild.textContent = 'Start model run'; }
}
$('run-form').addEventListener('submit', startRun);
$('refresh').addEventListener('click', loadModels);
$('prompt').addEventListener('input', () => $('char-count').textContent = `${$('prompt').value.length.toLocaleString()} / 20,000`);
$('export').addEventListener('click', async () => {
  try {
    const {runs} = await request('/api/runs');
    const blob = new Blob([JSON.stringify(runs, null, 2)], {type: 'application/json'});
    const link = document.createElement('a'); link.href = URL.createObjectURL(blob); link.download = 'lhs-studio-runs.json'; link.click(); URL.revokeObjectURL(link.href);
  } catch (error) { alert(`Export failed: ${error.message}`); }
});
loadModels(); loadHistory();
