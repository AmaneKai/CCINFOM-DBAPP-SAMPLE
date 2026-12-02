function renderTrendChart(cfg) {
  const fmt = cfg.unit === 'peso' ? v => '₱' + v.toLocaleString() : v => v + '%';
  return new Chart(document.getElementById(cfg.elementId), {
    type: 'line',
    data: {
      labels: cfg.labels,
      datasets: [{
        label: cfg.label, data: cfg.data, borderColor: cfg.borderColor,
        backgroundColor: cfg.backgroundColor, fill: true, tension: 0.3,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, max: cfg.maxValue, ticks: { callback: fmt } } },
    },
  });
}

function downloadReportPdf(filename) {
  const el = document.getElementById('report-content');
  if (!el) return;
  html2pdf().set({
    margin: 10, filename, image: { type: 'jpeg', quality: 0.98 },
    html2canvas: { scale: 2, useCORS: true },
    jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
  }).from(el).save();
}
