const read = (id) => JSON.parse(document.getElementById(id).textContent);
const color = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const charts = [];
const dollars = (value) => `$${value.toLocaleString("en-US")}`;

Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;

charts.push(new Chart(document.getElementById("sales-chart"), {
    type: "bar",
    data: {
        labels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        datasets: [{ data: read("sales-data"), backgroundColor: color("--accent"), borderRadius: 4 }],
    },
    options: {
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (item) => dollars(item.raw) } } },
        scales: { y: { beginAtZero: true, ticks: { callback: dollars } }, x: { grid: { display: false } } },
    },
}));

const revenueChart = document.getElementById("revenue-chart");
if (revenueChart) {
    const revenue = read("revenue-data");
    charts.push(new Chart(revenueChart, {
        type: "bar",
        data: {
            labels: revenue.labels,
            datasets: [{
                data: revenue.values,
                backgroundColor: color("--accent"),
                borderRadius: 4,
                maxBarThickness: 36,
            }],
        },
        options: {
            indexAxis: "y",
            maintainAspectRatio: false,
            plugins: { legend: { display: false }, tooltip: { callbacks: { label: (item) => dollars(item.raw) } } },
            scales: { x: { beginAtZero: true, ticks: { callback: dollars, maxTicksLimit: 4 } }, y: { grid: { display: false } } },
        },
    }));
}

// Charts are drawn on a canvas, so the colours must be set again when the theme changes.
function colorCharts() {
    charts.forEach((chart) => {
        chart.data.datasets[0].backgroundColor = color("--accent");
        Object.values(chart.options.scales).forEach((scale) => {
            scale.ticks.color = color("--muted");
            scale.grid.color = color("--line");
        });
        chart.update();
    });
}
colorCharts();
document.addEventListener("themechange", colorCharts);
