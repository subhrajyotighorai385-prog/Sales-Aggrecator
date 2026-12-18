/* Analytics page charts. */
(function () {
  "use strict";
  if (!window.HVACharts) return;
  var api = window.HVACharts;
  var data = api.readJSON("a-data");
  if (!data) return;

  var has = function (rows) { return Array.isArray(rows) && rows.length > 0; };

  if (has(data.monthly)) {
    api.groupedBar(
      "a-monthly",
      data.monthly.map(function (m) { return m.label; }),
      [
        { label: "Total sales", data: data.monthly.map(function (m) { return m.total; }), color: api.colors.cyan },
        { label: "Premium sales", data: data.monthly.map(function (m) { return m.premium; }), color: api.colors.violet },
      ]
    );
  }

  if (data.mix) {
    api.donut(
      "a-mix",
      ["Premium", "Normal"],
      [data.mix.premium, data.mix.normal],
      [api.colors.cyan, api.colors.violet]
    );
  }

  if (has(data.weekly)) {
    api.lineChart(
      "a-weekly",
      data.weekly.map(function (w) { return w.label; }),
      data.weekly.map(function (w) { return w.total; }),
      api.colors.cyan,
      true
    );
  }

  if (has(data.companies)) {
    api.horizontalBar(
      "a-companies",
      data.companies.map(function (c) { return c.company; }),
      data.companies.map(function (c) { return c.total; })
    );
  }

  if (has(data.categories)) {
    api.donut(
      "a-categories",
      data.categories.map(function (c) { return c.category; }),
      data.categories.map(function (c) { return c.total; }),
      api.colors.categories
    );
    api.renderCategoryLegend("category-legend", data.categories);
  }

  if (has(data.daily)) {
    api.lineChart(
      "a-daily",
      data.daily.map(function (d) { return d.label; }),
      data.daily.map(function (d) { return d.total; }),
      api.colors.violet,
      true
    );
  }
})();
