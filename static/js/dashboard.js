/* Dashboard: revenue + mix charts and the live premium finder panel. */
(function () {
  "use strict";
  if (!window.HVACharts) return;
  var api = window.HVACharts;

  /* ---- charts ------------------------------------------------------- */
  var revenue = api.readJSON("chart-revenue");
  if (revenue && revenue.labels && revenue.labels.length) {
    api.groupedBar("revenue-chart", revenue.labels, [
      { label: "Total sales", data: revenue.total, color: api.colors.cyan },
      { label: "Premium sales", data: revenue.premium, color: api.colors.violet },
    ]);
  }

  var mix = api.readJSON("chart-mix");
  if (mix) {
    api.donut(
      "mix-chart",
      ["Premium", "Normal"],
      [mix.premium, mix.normal],
      [api.colors.cyan, api.colors.violet]
    );
  }

  /* ---- premium finder ---------------------------------------------- */
  var input = document.getElementById("threshold-input");
  var slider = document.getElementById("threshold-slider");
  var apply = document.getElementById("threshold-apply");
  var countEl = document.getElementById("finder-count");
  var revenueEl = document.getElementById("finder-revenue");
  var listEl = document.getElementById("premium-list");
  var allLink = document.getElementById("premium-all-link");
  if (!input || !apply) return;

  function currentThreshold() {
    var value = parseFloat(input.value);
    if (isNaN(value) || value < 0) value = 0;
    return value;
  }

  function renderRows(rows) {
    if (!listEl) return;
    if (!rows.length) {
      listEl.innerHTML =
        '<li class="empty">No premium transactions at this threshold.</li>';
      return;
    }
    listEl.innerHTML = rows
      .slice(0, 5)
      .map(function (t) {
        var initial = (t.company || "?").charAt(0).toUpperCase();
        return (
          "<li>" +
          '<span class="mini-avatar">' + initial + "</span>" +
          '<span class="pl-meta"><strong>' + t.product + "</strong>" +
          "<small>" + t.company + " · " + t.date + "</small></span>" +
          '<b class="amount">' + api.formatINR(t.amount) + "</b></li>"
        );
      })
      .join("");
  }

  function refresh() {
    var threshold = currentThreshold();
    if (slider) slider.value = String(Math.min(threshold, Number(slider.max)));
    apply.textContent = "…";
    fetch("/api/premium?threshold=" + encodeURIComponent(threshold))
      .then(function (response) {
        if (!response.ok) throw new Error("request failed");
        return response.json();
      })
      .then(function (data) {
        if (countEl) countEl.textContent = data.premium_count;
        if (revenueEl) revenueEl.textContent = api.formatINR(data.premium_revenue);
        renderRows(data.transactions);
        if (allLink) {
          allLink.textContent =
            "View all " + data.premium_count + " premium transactions →";
          allLink.href = "/transactions?min_amount=" + threshold;
        }
      })
      .catch(function () {
        if (revenueEl) revenueEl.textContent = "unavailable";
      })
      .finally(function () {
        apply.textContent = "Apply";
      });
  }

  apply.addEventListener("click", refresh);
  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      refresh();
    }
  });
  if (slider) {
    slider.addEventListener("input", function () {
      input.value = slider.value;
    });
    slider.addEventListener("change", refresh);
  }
})();
