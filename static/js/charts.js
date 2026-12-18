/* Chart.js helpers + shared INR formatting for the HVA workspace. */
(function () {
  "use strict";

  if (typeof Chart === "undefined") return;

  var CYAN = "#22d3ee";
  var VIOLET = "#a78bfa";
  var GRID = "rgba(148,163,184,0.12)";
  var TICKS = "#8296ad";

  Chart.defaults.color = TICKS;
  Chart.defaults.borderColor = GRID;
  Chart.defaults.font.family =
    "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
  Chart.defaults.font.size = 11;
  Chart.defaults.plugins.legend.display = false;
  Chart.defaults.plugins.tooltip.backgroundColor = "#0b1420";
  Chart.defaults.plugins.tooltip.borderColor = "rgba(34,211,238,0.35)";
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.titleColor = "#e2e8f0";
  Chart.defaults.plugins.tooltip.bodyColor = "#cbd5e1";
  Chart.defaults.plugins.tooltip.cornerRadius = 8;

  var CATEGORY_COLORS = [
    "#22d3ee", "#a3e635", "#f472b6", "#c4b5fd", "#818cf8",
    "#fb923c", "#fbbf24", "#38bdf8", "#94a3b8",
  ];

  /* Indian digit grouping: 853671 -> ₹8,53,671.00 */
  function formatINR(value, decimals) {
    decimals = decimals == null ? 2 : decimals;
    var number = Number(value) || 0;
    var sign = number < 0 ? "-" : "";
    var fixed = Math.abs(number).toFixed(decimals);
    var parts = fixed.split(".");
    var whole = parts[0];
    var out = whole;
    if (whole.length > 3) {
      var tail = whole.slice(-3);
      var head = whole.slice(0, -3);
      var groups = [];
      while (head.length > 2) {
        groups.unshift(head.slice(-2));
        head = head.slice(0, -2);
      }
      if (head) groups.unshift(head);
      out = groups.join(",") + "," + tail;
    }
    return sign + "₹" + out + (parts[1] ? "." + parts[1] : "");
  }

  function readJSON(id) {
    var node = document.getElementById(id);
    if (!node) return null;
    try {
      return JSON.parse(node.textContent);
    } catch (error) {
      console.error("chart data parse failed:", id, error);
      return null;
    }
  }

  function moneyTooltip(context) {
    var label = context.dataset.label ? context.dataset.label + ": " : "";
    return label + formatINR(context.parsed.y != null ? context.parsed.y : context.parsed);
  }

  function groupedBar(canvasId, labels, series) {
    var canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    return new Chart(canvas, {
      type: "bar",
      data: {
        labels: labels,
        datasets: series.map(function (s) {
          return {
            label: s.label,
            data: s.data,
            backgroundColor: s.color,
            borderRadius: 6,
            borderSkipped: false,
            maxBarThickness: 34,
          };
        }),
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            display: true,
            position: "top",
            align: "end",
            labels: { usePointStyle: true, pointStyle: "circle", boxWidth: 8 },
          },
          tooltip: { callbacks: { label: moneyTooltip } },
        },
        scales: {
          x: { grid: { display: false }, ticks: { maxRotation: 0 } },
          y: {
            beginAtZero: true,
            grid: { color: GRID },
            ticks: {
              callback: function (value) {
                return "₹" + Number(value).toLocaleString("en-IN");
              },
            },
          },
        },
      },
    });
  }

  function donut(canvasId, labels, data, colors) {
    var canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    return new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: labels,
        datasets: [{
          data: data,
          backgroundColor: colors,
          borderColor: "#0a121e",
          borderWidth: 3,
          hoverOffset: 6,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "72%",
        plugins: {
          tooltip: { callbacks: { label: moneyTooltip } },
        },
      },
    });
  }

  function lineChart(canvasId, labels, data, color, fill) {
    var canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    var ctx = canvas.getContext("2d");
    var gradient = ctx.createLinearGradient(0, 0, 0, 260);
    gradient.addColorStop(0, color + "44");
    gradient.addColorStop(1, color + "05");
    return new Chart(canvas, {
      type: "line",
      data: {
        labels: labels,
        datasets: [{
          label: "Sales",
          data: data,
          borderColor: color,
          backgroundColor: fill ? gradient : "transparent",
          fill: !!fill,
          tension: 0.35,
          pointRadius: data.length > 40 ? 0 : 3,
          pointBackgroundColor: color,
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          tooltip: { callbacks: { label: moneyTooltip } },
        },
        scales: {
          x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 8 } },
          y: {
            beginAtZero: true,
            grid: { color: GRID },
            ticks: {
              callback: function (value) {
                return "₹" + Number(value).toLocaleString("en-IN");
              },
            },
          },
        },
      },
    });
  }

  function horizontalBar(canvasId, labels, data) {
    var canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    return new Chart(canvas, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [{
          data: data,
          backgroundColor: CYAN,
          borderRadius: 6,
          borderSkipped: false,
          maxBarThickness: 18,
        }],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: { callbacks: { label: moneyTooltip } },
        },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: GRID },
            ticks: {
              callback: function (value) {
                return "₹" + Number(value).toLocaleString("en-IN");
              },
            },
          },
          y: { grid: { display: false } },
        },
      },
    });
  }

  function renderCategoryLegend(elementId, categories) {
    var host = document.getElementById(elementId);
    if (!host) return;
    host.innerHTML = categories
      .map(function (item, index) {
        var color = CATEGORY_COLORS[index % CATEGORY_COLORS.length];
        return (
          '<span><i class="dot" style="background:' + color + '"></i> ' +
          item.category + " <strong>" + formatINR(item.total) + "</strong></span>"
        );
      })
      .join("");
  }

  window.HVACharts = {
    formatINR: formatINR,
    readJSON: readJSON,
    groupedBar: groupedBar,
    donut: donut,
    lineChart: lineChart,
    horizontalBar: horizontalBar,
    renderCategoryLegend: renderCategoryLegend,
    colors: { cyan: CYAN, violet: VIOLET, categories: CATEGORY_COLORS },
  };
})();
