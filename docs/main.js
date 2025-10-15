async function fetchText(path) {
  const res = await fetch(path, { cache: 'no-store' });
  if (!res.ok) throw new Error(`Failed to fetch ${path}`);
  return res.text();
}

function renderMeta(meta) {
  const c = document.getElementById('meta');
  c.innerHTML = '';
  const pills = [
    ['Energy table', meta.energy_table],
    ['Year range', `${meta.year_min}–${meta.year_max}`],
    ['Records', String(meta.records)],
  ];
  const div = document.createElement('div');
  pills.forEach(([k, v]) => {
    const span = document.createElement('span');
    span.className = 'pill';
    span.textContent = `${k}: ${v}`;
    div.appendChild(span);
  });
  c.appendChild(div);
}

function renderTable(rows) {
  const el = document.getElementById('table');
  el.innerHTML = '';
  if (!rows.length) return;
  const table = document.createElement('table');
  const thead = document.createElement('thead');
  const trh = document.createElement('tr');
  Object.keys(rows[0]).forEach(h => {
    const th = document.createElement('th');
    th.textContent = h;
    trh.appendChild(th);
  });
  thead.appendChild(trh);
  const tbody = document.createElement('tbody');
  rows.forEach(r => {
    const tr = document.createElement('tr');
    Object.values(r).forEach(v => {
      const td = document.createElement('td');
      td.textContent = v;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  table.appendChild(thead);
  table.appendChild(tbody);
  el.appendChild(table);
}

function renderStats(rows) {
  const el = document.getElementById('stats');
  if (!rows.length) return;
  const r = rows[0];
  const table = document.createElement('table');
  const tbody = document.createElement('tbody');
  for (const [k, v] of Object.entries(r)) {
    const tr = document.createElement('tr');
    const th = document.createElement('th');
    th.textContent = k;
    const td = document.createElement('td');
    td.textContent = Number.isFinite(+v) ? (+v).toFixed(4) : v;
    tr.appendChild(th);
    tr.appendChild(td);
    tbody.appendChild(tr);
  }
  table.appendChild(tbody);
  el.appendChild(table);
}

function toFloat(a) { const x = parseFloat(a); return Number.isFinite(x) ? x : null; }

function renderChart(data) {
  const years = data.map(r => +r.year);
  const prices = data.map(r => toFloat(r.brent_avg_usd));
  const energy = data.map(r => toFloat(r.energy_value));

  const trace1 = {
    x: years, y: prices, name: 'Brent avg (USD)', type: 'scatter', mode: 'lines+markers', yaxis: 'y1'
  };
  const trace2 = {
    x: years, y: energy, name: 'Energy value', type: 'scatter', mode: 'lines+markers', yaxis: 'y2'
  };
  const layout = {
    paper_bgcolor: '#0b0c10', plot_bgcolor: '#0b0c10',
    font: { color: '#e6edf3' },
    margin: { t: 36, r: 36, b: 48, l: 48 },
    xaxis: { title: 'Year', gridcolor: '#20242c' },
    yaxis: { title: 'Brent avg (USD)', gridcolor: '#20242c' },
    yaxis2: { title: 'Energy value (units)', overlaying: 'y', side: 'right' },
    legend: { orientation: 'h', x: 0, y: 1.15 },
  };
  Plotly.newPlot('chart', [trace1, trace2], layout, { displayModeBar: true, responsive: true });
}

async function main() {
  try {
    const [csvText, statsText, metaText] = await Promise.all([
      fetchText('assets/combined.csv'),
      fetchText('assets/stats.csv'),
      fetchText('assets/combined.meta.json')
    ]);
    const combined = Papa.parse(csvText, { header: true, dynamicTyping: true }).data.filter(r => r.year);
    const stats = Papa.parse(statsText, { header: true, dynamicTyping: true }).data.filter(r => r.pearson_r !== undefined);
    const meta = JSON.parse(metaText);
    renderMeta(meta);
    renderChart(combined);
    renderTable(combined);
    renderStats(stats);
  } catch (e) {
    console.error(e);
    document.getElementById('meta').textContent = 'Failed to load site assets. Run the site export step.';
  }
}

main();

