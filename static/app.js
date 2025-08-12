async function analyze() {
  const labsEl = document.getElementById('labsFile');
  const exEl = document.getElementById('exposureFile');
  const status = document.getElementById('status');
  status.textContent = 'Uploading…';

  if (!labsEl.files.length) {
    alert('Please choose a Labs CSV');
    status.textContent = '';
    return;
  }
  const form = new FormData();
  form.append('labs', labsEl.files[0]);
  if (exEl.files.length) form.append('exposure', exEl.files[0]);

  try {
    const res = await fetch('/api/analyze/hepatic', { method: 'POST', body: form });
    if (!res.ok) throw new Error('Server error');
    const data = await res.json();
    status.textContent = 'Analyzed';
    renderBadge(data.badge_count);
    renderPlot(data.scatter_points, data.thresholds);
    renderTable(data.hys_candidates);
  } catch (e) {
    console.error(e);
    status.textContent = 'Error: ' + e.message;
  }
}

function renderBadge(count) {
  const el = document.getElementById('hyBadge');
  el.textContent = 'Hy\u2019s Law: ' + count;
  el.classList.toggle('ok', count === 0);
  el.classList.toggle('warn', count > 0);
}

function renderPlot(points, thr) {
  const trace = {
    x: points.map(p => p.alt_x),
    y: points.map(p => p.tbil_y),
    text: points.map(p => p.subject_id + (p.hy_candidate ? ' (Hy)' : '')),
    mode: 'markers',
    type: 'scatter',
    marker: {
      size: points.map(p => p.hy_candidate ? 12 : 9),
      symbol: points.map(p => p.hy_candidate ? 'diamond' : 'circle'),
      line: { width: 1 }
    }
  };

  // threshold lines
  const shapes = [];
  if (thr) {
    shapes.push(
      { type: 'line', x0: thr.alt3, x1: thr.alt3, y0: 0, y1: Math.max(5, ...points.map(p=>p.tbil_y||0)), line: { dash: 'dot' }},
      { type: 'line', x0: thr.alt5, x1: thr.alt5, y0: 0, y1: Math.max(5, ...points.map(p=>p.tbil_y||0)), line: { dash: 'dash' }},
      { type: 'line', x0: 0, x1: Math.max(5, ...points.map(p=>p.alt_x||0)), y0: thr.tbil2, y1: thr.tbil2, line: { dash: 'dash' }}
    );
  }

  const layout = {
    title: 'eDISH (ALT×ULN vs TBIL×ULN)',
    xaxis: { title: 'ALT × ULN' },
    yaxis: { title: 'TBIL × ULN' },
    shapes
  };

  Plotly.newPlot('plot', [trace], layout, {responsive: true});
}

function renderTable(rows) {
  const tbody = document.querySelector('#hyTable tbody');
  tbody.innerHTML = '';
  rows
    .filter(r => r.index_date !== null) // only rows that truly meet Hy's window condition
    .forEach(r => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${r.subject_id}</td>
        <td>${r.index_date || ''}</td>
        <td>${fmt(r.max_alt_xuln)}</td>
        <td>${fmt(r.max_ast_xuln)}</td>
        <td>${fmt(r.max_tbil_xuln)}</td>
        <td>${r.r_ratio != null ? r.r_ratio.toFixed(2) : ''}</td>
        <td>${r.pattern || ''}</td>
        <td>${r.on_treatment == null ? '' : (r.on_treatment ? 'Yes' : 'No')}</td>
      `;
      tbody.appendChild(tr);
    });
}

function fmt(x) { return (x == null || isNaN(x)) ? '' : x.toFixed(2); }

document.getElementById('analyzeBtn').addEventListener('click', analyze);
