/** @odoo-module **/
/**
 * GigaChartWidget — OWL component wrapping Chart.js.
 * Handles bar, line, pie, doughnut, and area chart types.
 * Uses the Chart global loaded from chart.min.js in the asset bundle.
 */

import { Component, useRef, onMounted, onPatched, onWillUnmount, useState } from "@odoo/owl";

// Default chart options shared across all types
function getBaseOptions(type) {
    const isHorizontal = false;
    return {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
            duration: 450,
            easing: 'easeInOutQuart',
        },
        plugins: {
            legend: {
                display: ['pie', 'doughnut'].includes(type),
                position: 'bottom',
                labels: {
                    usePointStyle: true,
                    pointStyleWidth: 8,
                    padding: 16,
                    font: { size: 12, family: "'Inter', system-ui, sans-serif" },
                    color: '#64748B',
                },
            },
            tooltip: {
                backgroundColor: 'rgba(15, 23, 42, 0.92)',
                titleColor: '#F8FAFC',
                bodyColor: '#CBD5E1',
                borderColor: 'rgba(255,255,255,0.08)',
                borderWidth: 1,
                cornerRadius: 10,
                padding: { x: 14, y: 10 },
                displayColors: true,
                boxWidth: 10,
                boxHeight: 10,
                boxPadding: 4,
                callbacks: {
                    label(ctx) {
                        let label = ctx.dataset.label || '';
                        const raw = ctx.parsed.y ?? ctx.parsed ?? 0;
                        const val = typeof raw === 'number' && raw >= 1000
                            ? raw.toLocaleString() : raw;
                        return label ? ` ${label}: ${val}` : ` ${val}`;
                    }
                }
            },
        },
        scales: ['pie', 'doughnut'].includes(type) ? {} : {
            x: {
                grid: { display: false },
                ticks: {
                    color: '#94A3B8',
                    font: { size: 11, family: "'Inter', system-ui, sans-serif" },
                    maxTicksLimit: 10,
                    maxRotation: 40,
                },
                border: { display: false },
            },
            y: {
                grid: {
                    color: 'rgba(226, 232, 240, 0.6)',
                    drawBorder: false,
                },
                ticks: {
                    color: '#94A3B8',
                    font: { size: 11, family: "'Inter', system-ui, sans-serif" },
                    maxTicksLimit: 6,
                    callback(val) {
                        if (Math.abs(val) >= 1_000_000) return (val/1_000_000).toFixed(1) + 'M';
                        if (Math.abs(val) >= 1_000)     return (val/1_000).toFixed(1) + 'K';
                        return val;
                    },
                },
                border: { display: false },
            },
        },
    };
}

function buildDoughnutCenterPlugin(label) {
    return {
        id: 'gigaDoughnutCenter',
        afterDraw(chart) {
            if (chart.config.type !== 'doughnut') return;
            const { ctx, chartArea } = chart;
            const cx = (chartArea.left + chartArea.right) / 2;
            const cy = (chartArea.top + chartArea.bottom) / 2;
            const total = chart.data.datasets[0]?.data?.reduce((a, b) => a + b, 0) || 0;
            const display = total >= 1_000_000
                ? (total/1_000_000).toFixed(1) + 'M'
                : total >= 1_000
                    ? (total/1_000).toFixed(1) + 'K'
                    : total;

            ctx.save();
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.font = `700 1.4rem 'Inter', system-ui, sans-serif`;
            ctx.fillStyle = '#0F172A';
            ctx.fillText(display, cx, cy - 8);
            ctx.font = `400 0.75rem 'Inter', system-ui, sans-serif`;
            ctx.fillStyle = '#94A3B8';
            ctx.fillText(label || 'Total', cx, cy + 12);
            ctx.restore();
        }
    };
}

export class GigaChartWidget extends Component {
    static template = 'giga_dashboard.ChartWidget';
    static props = {
        widgetId: { type: Number },
        widgetType: { type: String },
        data: { type: [Object, null] },
        loading: { type: Boolean },
        error: { type: [String, null] },
        colorScheme: { type: String, optional: true },
        name: { type: String },
    };

    setup() {
        this.chartRef = useRef('chartCanvas');
        this.chart = null;
        this.state = useState({ hasInit: false });

        onMounted(() => {
            if (this.props.data && !this.props.loading) {
                this._renderChart();
            }
            this.state.hasInit = true;
        });

        onPatched(() => {
            if (this.props.data && !this.props.loading) {
                if (this.chart) {
                    this._updateChart();
                } else {
                    this._renderChart();
                }
            }
        });

        onWillUnmount(() => {
            this._destroyChart();
        });
    }

    _renderChart() {
        const canvas = this.chartRef.el;
        if (!canvas) return;
        this._destroyChart();

        const data = this.props.data;
        if (!data || !data.labels) return;

        const chartType = data.type || 'bar';
        const options = getBaseOptions(chartType);
        const plugins = chartType === 'doughnut'
            ? [buildDoughnutCenterPlugin(this.props.name)]
            : [];

        this.chart = new Chart(canvas, {
            type: chartType,
            data: {
                labels: data.labels,
                datasets: data.datasets || [],
            },
            options,
            plugins,
        });
    }

    _updateChart() {
        if (!this.chart || !this.props.data?.labels) return;
        this.chart.data.labels = this.props.data.labels;
        this.chart.data.datasets = this.props.data.datasets || [];
        this.chart.update('active');
    }

    _destroyChart() {
        if (this.chart) {
            this.chart.destroy();
            this.chart = null;
        }
    }
}
