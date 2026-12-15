const $ = (id) => document.getElementById(id);
const base = '/api/v1/aggregator';
const canvas = $('chart');
const plot = canvas.getContext('2d');
const modal = $('backtest');
const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const decimal = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const dayFormat = new Intl.DateTimeFormat('en-US', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const utcTime = new Intl.DateTimeFormat('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'UTC' });
const DAY = 86_400_000;
const ORDER = { up: '#9de7ba', down: '#e5968b' };
const labels = { live: 'Live · provisional', confirmed: 'Confirmed', reconnecting: 'Reconnecting', gap: 'Incomplete data' };
const state = { chart: null, ranking: null, generation: 0, rankingRequest: 0, chartRequest: 0, hover: null, nextLiveExplanation: 0 };

async function api(path, body) {
  const response = await fetch(`${base}${path}`, body ? {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  } : { cache: 'no-store' });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data.error?.message || 'Request failed. Try again.');
    error.code = data.error?.code;
    throw error;
  }
  return data;
}

function query() {
  const params = new URLSearchParams({ horizon: $('horizon').value });
  if ($('date').value) params.set('date', $('date').value);
  return params;
}

function renderChart(chart) {
  state.chart = chart;
  const last = chart.candles.at(-1);
  const first = chart.candles[0];
  $('date').min = chart.first_date;
  $('date').max = new Date(Date.parse(chart.utc_today) - DAY).toISOString().slice(0, 10);
  const provisional = { reconnecting: 'Live updates paused', gap: 'Provisional · missing data' };
  $('market-status').textContent = (chart.provisional_date && provisional[chart.status]) || labels[chart.status];
  $('market-status').dataset.state = chart.status;
  $('price').textContent = last ? currency.format(last.close) : '—';
  $('change').textContent = '';
  const previous = chart.candles.at(-2);
  if (previous && Date.parse(last.date) - Date.parse(previous.date) === DAY) {
    const rate = 100 * (last.close / previous.close - 1);
    $('change').textContent = `${rate >= 0 ? '+' : ''}${decimal.format(rate)}%`;
    $('change').dataset.side = rate < 0 ? 'down' : 'up';
  }
  $('chart-range').textContent = first ? `${first.date} — ${last.date} · UTC` : `Through ${chart.as_of} UTC`;
  $('chart-update').textContent = chart.updated_at ? `${utcTime.format(new Date(chart.updated_at))} UTC` : '';
  const messages = {
    gap: 'Analysis requires 38 consecutive daily candles.',
    reconnecting: 'Waiting for a new Coinbase trade.',
  };
  $('chart-message').textContent = messages[chart.status] || '';
  $('chart-message').hidden = !messages[chart.status];
  canvas.setAttribute('aria-label', last
    ? `Daily SOL/USD candles through ${last.date} UTC. Last price ${currency.format(last.close)}.`
    : 'No daily SOL/USD candles available.');
  draw();
}

function draw() {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  plot.scale(scale, scale);
  const chart = state.chart;
  const bars = chart?.candles || [];
  if (!bars.length || width < 100) return;
  const plotWidth = width - 72;
  const heightUsable = height - 46;
  const start = Date.parse(chart.as_of) - 37 * DAY;
  const low = Math.min(...bars.map((bar) => bar.low));
  const high = Math.max(...bars.map((bar) => bar.high));
  const pad = (high - low) * .08 || low * .01;
  const min = low - pad;
  const max = high + pad;
  const x = (index) => 5 + (index + .5) * plotWidth / 38;
  const y = (price) => 18 + heightUsable * (max - price) / (max - min);
  const line = (x1, y1, x2, y2) => {
    plot.beginPath(); plot.moveTo(x1, y1); plot.lineTo(x2, y2); plot.stroke();
  };
  plot.font = '11px "Segoe UI", sans-serif';
  plot.fillStyle = '#a6b7b0';
  plot.strokeStyle = '#2d3936';
  plot.textBaseline = 'middle';
  for (let i = 0; i <= 5; i++) {
    const value = max - (max - min) * i / 5;
    line(4, y(value), plotWidth + 6, y(value));
    plot.fillText(decimal.format(value), plotWidth + 13, y(value));
  }
  const step = width < 450 ? 12 : 8;
  for (let i = 0; i < 38; i += step) {
    plot.fillText(dayFormat.format(new Date(start + i * DAY)), x(i), height - 9);
  }
  const body = Math.max(2, plotWidth / 65);
  for (const bar of bars) {
    const center = x((Date.parse(bar.date) - start) / DAY);
    const color = bar.close >= bar.open ? ORDER.up : ORDER.down;
    plot.strokeStyle = color;
    plot.fillStyle = color;
    line(center, y(bar.high), center, y(bar.low));
    const top = y(Math.max(bar.open, bar.close));
    const length = Math.max(2, Math.abs(y(bar.close) - y(bar.open)));
    if (bar.date === chart.provisional_date) {
      plot.strokeRect(center - body / 2, top, body, length);
    } else {
      plot.fillRect(center - body / 2, top, body, length);
    }
  }
  if (state.hover !== null) {
    const index = Math.floor((state.hover - 5) / plotWidth * 38);
    const bar = bars.find((item) => Date.parse(item.date) === start + index * DAY);
    if (bar) {
      plot.strokeStyle = '#83a698';
      plot.setLineDash([3, 4]);
      line(x(index), 12, x(index), height - 23);
      $('tooltip').textContent = `${bar.date} · O ${decimal.format(bar.open)} · H ${decimal.format(bar.high)} · L ${decimal.format(bar.low)} · C ${decimal.format(bar.close)}`;
      $('tooltip').hidden = false;
      return;
    }
  }
  $('tooltip').hidden = true;
}

function renderEvidence(card, facts, gemini) {
  const list = card.querySelector('.analysis ul');
  const heading = card.querySelector('.analysis h4');
  const label = card.querySelector('.ai-selection');
  heading.textContent = gemini ? 'Gemini analysis' : 'Pattern evidence';
  label.hidden = !gemini;
  label.textContent = 'Gemini selected these facts from the chart.';
  list.replaceChildren(...facts.map((fact) => {
    const item = document.createElement('li');
    item.textContent = fact.text;
    return item;
  }));
}

function sampleSummary(card, horizon) {
  return `${card.totals.correct} of ${card.totals.evaluated} moved in the expected direction after ${horizon} days`;
}

function renderRanking(result) {
  const live = result.ranking_mode === 'live_similarity';
  const focusedMethod = document.activeElement?.closest('.card')?.dataset.method;
  $('ranking-title').textContent = live ? 'Top 3 live candidates' : 'Top patterns';
  $('ranking-date').textContent = live && result.chart.status === 'live'
    ? `Ranked by difference from baseline · ${utcTime.format(new Date(result.calculated_at))} UTC · Horizon ${result.horizon} days`
    : `Horizon ${result.horizon} days · Analysis ${result.chart.as_of} UTC`;
  $('ranking-note').hidden = true;
  const cards = result.recommendations.map((data) => {
    const item = $('card-template').content.firstElementChild.cloneNode(true);
    item.dataset.method = data.method_id;
    item.dataset.live = live;
    item.querySelector('h3').textContent = data.name;
    const direction = item.querySelector('.direction');
    direction.dataset.side = data.direction;
    direction.textContent = data.direction === 'bullish' ? '↑ Up' : '↓ Down';
    const pattern = item.querySelector('.pattern-state');
    pattern.hidden = !live;
    pattern.dataset.detected = data.detected;
    pattern.textContent = data.detected ? 'Provisional detection' : 'Developing pattern';
    if (live) {
      const metrics = item.querySelector('.metrics');
      metrics.prepend(metrics.lastElementChild);
      item.querySelector('.similarity-label').textContent = 'Difference from baseline';
    }
    const rate = data.totals.accuracy_pct;
    item.querySelector('.accuracy').textContent = rate === null ? '—' : `${decimal.format(rate)}%`;
    const score = `${decimal.format(data.similarity)}/100`;
    const primary = item.querySelector('.similarity');
    primary.textContent = score;
    if (live) {
      const comparison = data.shape_comparison;
      const detail = item.querySelector('.comparison');
      detail.hidden = false;
      if (comparison) {
        const delta = comparison.points_above_baseline;
        primary.textContent = `${delta > 0 ? '+' : ''}${decimal.format(delta)} poin`;
        detail.textContent = `Shape score ${score} · median ${decimal.format(comparison.baseline)}/100 of ${comparison.reference_windows} reference charts.`;
      } else {
        primary.textContent = '—';
        detail.textContent = `Shape score ${score} · insufficient references.`;
      }
    }
    item.querySelector('.sample').textContent = rate === null
      ? `${data.totals.evaluated} of 10 required evaluated matches.`
      : `${sampleSummary(data, result.horizon)}.`;
    item.querySelector('.small-sample').hidden = !data.small_sample;
    renderEvidence(item, data.evidence.slice(0, 2), false);
    item.querySelector('button').addEventListener('click', () => openBacktest(result.snapshot_id, data));
    return item;
  });
  $('cards').replaceChildren(...cards);
  cards.find((card) => card.dataset.method === focusedMethod)?.querySelector('button').focus({ preventScroll: true });
  const empty = $('card-status');
  empty.hidden = cards.length > 0;
  empty.textContent = {
    gap: 'Analysis menunggu 38 daily candles berurutan.',
    reconnecting: 'Ranking will resume when Coinbase trades arrive.',
  }[result.chart.status] || (live ? 'No comparable patterns.'
    : 'No matching method has ten eligible historical events.');
  if (!cards.length && $('date').value !== '2026-11-25' && $('date').max >= '2026-11-25') {
    const example = document.createElement('button');
    example.className = 'secondary example';
    example.textContent = 'View example from Nov 25, 2026';
    example.addEventListener('click', () => {
      $('date').value = '2026-11-25'; $('horizon').value = '7'; selectChart();
    });
    empty.append(example);
  }
}

function changedCandles(chart, rankedChart) {
  if (!rankedChart || rankedChart.status !== chart.status || rankedChart.as_of !== chart.as_of ||
      rankedChart.candles.length !== chart.candles.length) return true;
  return chart.candles.some((bar, i) => {
    const previous = rankedChart.candles[i];
    return ['date', 'open', 'high', 'low', 'close'].some((key) => previous[key] !== bar[key]);
  });
}

async function loadExplanation(snapshot, generation) {
  try {
    const result = await api(`/explanations/${snapshot}`);
    if (generation !== state.generation || state.ranking?.snapshot_id !== result.snapshot_id) return;
    for (const card of $('cards').children) {
      const evidence = result.evidence[card.dataset.method];
      if (result.status === 'gemini' && evidence) renderEvidence(card, evidence, true);
      else {
        const label = card.querySelector('.ai-selection');
        label.textContent = {
          not_configured: 'Gemini is not configured.',
          rate_limited: 'Waiting for Gemini quota.',
          unavailable: 'Gemini is temporarily unavailable.',
        }[result.status] || '';
        label.hidden = !label.textContent;
      }
    }
  } catch {
    // The backend evidence is already visible for this snapshot.
  }
}

async function refreshRanking({ showLoading = false } = {}) {
  const request = ++state.rankingRequest;
  const generation = state.generation;
  const button = $('refresh');
  if (showLoading) {
    $('card-status').hidden = false;
    $('card-status').textContent = 'Analyzing Coinbase candles…';
    $('cards').replaceChildren();
  }
  button.disabled = true;
  try {
    const result = await api(`/recommendations?${query()}`);
    if (request !== state.rankingRequest || generation !== state.generation) return;
    if (!state.chart || $('date').value) renderChart(result.chart);
    if (result.ranking_mode === 'live_similarity' && result.chart.status !== 'live' &&
        state.ranking?.chart.as_of === result.chart.as_of && state.ranking.recommendations.length) {
      $('ranking-note').textContent = 'Live data delayed. Showing the last available snapshot.';
      $('ranking-note').hidden = false;
      return;
    }
    if (state.ranking?.snapshot_id !== result.snapshot_id || showLoading) renderRanking(result);
    else $('ranking-note').hidden = true;
    state.ranking = result;
    if (result.recommendations.length) {
      if (result.ranking_mode === 'historical') void loadExplanation(result.snapshot_id, generation);
      else if (performance.now() >= state.nextLiveExplanation) {
        state.nextLiveExplanation = performance.now() + 60000;
        void loadExplanation(result.snapshot_id, generation);
      }
    }
  } catch (error) {
    if (request !== state.rankingRequest || generation !== state.generation) return;
    if (!$('date').value && state.ranking?.recommendations.length) {
      $('ranking-note').textContent = `${error.message} Showing the last available snapshot.`;
      $('ranking-note').hidden = false;
      return;
    }
    $('cards').replaceChildren();
    $('card-status').hidden = false;
    $('card-status').textContent = error.message;
    state.ranking = null;
  } finally {
    if (request === state.rankingRequest) button.disabled = false;
  }
}

async function refreshChart() {
  const request = ++state.chartRequest;
  const generation = state.generation;
  try {
    const chart = await api(`/chart?${query()}`);
    if (request !== state.chartRequest || generation !== state.generation) return;
    renderChart(chart);
    const recovered = chart.status === 'live' && !$('ranking-note').hidden;
    if (!$('date').value && !$('refresh').disabled && (recovered || changedCandles(chart, state.ranking?.chart))) {
      void refreshRanking();
    }
  } catch (error) {
    if (request !== state.chartRequest || generation !== state.generation) return;
    $('market-status').textContent = 'Data delayed';
    $('market-status').dataset.state = 'reconnecting';
    $('chart-message').textContent = error.message;
    $('chart-message').hidden = false;
  }
}

function selectChart() {
  state.generation++;
  state.ranking = null;
  state.chart = null;
  $('ranking-date').textContent = 'Ranked by historical accuracy';
  $('market-status').textContent = 'Loading';
  $('price').textContent = '—';
  $('change').textContent = '';
  $('chart-update').textContent = '';
  $('chart-message').hidden = true;
  $('ranking-note').hidden = true;
  $('tooltip').hidden = true;
  draw();
  void refreshChart();
  void refreshRanking({ showLoading: true });
}

async function openBacktest(snapshot, card) {
  $('backtest-title').textContent = `Backtest ${card.name}`;
  $('backtest-summary').textContent = 'Loading historical events…';
  $('backtest-details').replaceChildren();
  $('backtest-reload').hidden = true;
  const request = modal.dataset.request = crypto.randomUUID();
  modal.showModal();
  try {
    const result = await api('/backtests', { snapshot_id: snapshot, method_id: card.method_id });
    if (request !== modal.dataset.request || !modal.open) return;
    const rate = result.recommendation.totals.accuracy_pct;
    $('backtest-summary').textContent = rate === null
      ? `${sampleSummary(result.recommendation, result.horizon)}. Percentages require at least ten events.`
      : `${sampleSummary(result.recommendation, result.horizon)} (${decimal.format(rate)}%).`;
    if (!result.matches.length) return;
    const table = document.createElement('table');
    const header = table.createTHead().insertRow();
    for (const label of ['Signal date', 'Evaluation date', 'Shape score', 'Change', 'Outcome']) {
      const cell = document.createElement('th'); cell.scope = 'col'; cell.textContent = label; header.append(cell);
    }
    const body = table.createTBody();
    for (const match of result.matches) {
      const row = body.insertRow();
      for (const value of [match.confirmation_date, match.evaluation_date,
        `${decimal.format(match.score)}/100`, `${decimal.format(match.return_pct)}%`]) {
        row.insertCell().textContent = value;
      }
      const outcome = row.insertCell();
      outcome.dataset.correct = match.outcome === 'correct';
      outcome.textContent = match.outcome === 'correct' ? 'Correct' : 'Incorrect';
    }
    $('backtest-details').append(table);
  } catch (error) {
    if (request !== modal.dataset.request || !modal.open) return;
    $('backtest-summary').textContent = error.message;
    $('backtest-reload').hidden = error.code !== 'SNAPSHOT_EXPIRED';
  }
}

$('controls').addEventListener('submit', (event) => { event.preventDefault(); selectChart(); });
$('date').addEventListener('change', selectChart);
$('horizon').addEventListener('change', selectChart);
$('live').addEventListener('click', () => { $('date').value = ''; selectChart(); });
$('refresh').addEventListener('click', () => { void refreshRanking(); void refreshChart(); });
$('backtest-reload').addEventListener('click', () => { modal.close(); void refreshRanking({ showLoading: true }); });
canvas.addEventListener('pointermove', (event) => { state.hover = event.offsetX; draw(); });
canvas.addEventListener('pointerleave', () => { state.hover = null; draw(); });
new ResizeObserver(draw).observe(canvas);
setInterval(() => { if (!$('date').value) void refreshChart(); }, 5000);
setInterval(() => { if (!$('date').value && !$('refresh').disabled) void refreshRanking(); }, 65000);
selectChart();
