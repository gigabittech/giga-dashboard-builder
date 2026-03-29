/** @odoo-module **/
/**
 * Counter and KPI Card OWL Components.
 */

import { Component, onMounted, useRef } from "@odoo/owl";

// Animate a number from 0 to target over ~800ms
function animateCounter(el, target, duration = 800) {
    if (!el || typeof target !== 'number' || !isFinite(target)) return;
    const start = performance.now();
    const startVal = 0;

    function step(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        // Ease-out cubic
        const ease = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(startVal + (target - startVal) * ease);
        el.textContent = current >= 1_000_000
            ? (current / 1_000_000).toFixed(1) + 'M'
            : current >= 1_000
                ? (current / 1_000).toFixed(1) + 'K'
                : current.toLocaleString();
        if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}

// ─────────────────────────────────────────────────────────────────────────────
// Counter Widget
// ─────────────────────────────────────────────────────────────────────────────
export class GigaCounterWidget extends Component {
    static template = 'giga_dashboard.CounterWidget';
    static props = {
        data: { type: [Object, null] },
        colorScheme: { type: String, optional: true },
    };

    setup() {
        this.valueRef = useRef('valueEl');
        onMounted(() => {
            if (this.props.data?.value != null) {
                animateCounter(this.valueRef.el, Number(this.props.data.value));
            }
        });
    }

    get icon() {
        return this.props.data?.icon || 'fa-bar-chart';
    }
    get scheme() {
        return this.props.colorScheme || 'indigo';
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// KPI Card Widget
// ─────────────────────────────────────────────────────────────────────────────
export class GigaKpiCardWidget extends Component {
    static template = 'giga_dashboard.KpiCardWidget';
    static props = {
        data: { type: [Object, null] },
        colorScheme: { type: String, optional: true },
    };

    setup() {
        this.valueRef = useRef('valueEl');
        onMounted(() => {
            if (this.props.data?.value != null) {
                animateCounter(this.valueRef.el, Number(this.props.data.value));
            }
        });
    }

    get icon()      { return this.props.data?.icon || 'fa-tachometer'; }
    get scheme()    { return this.props.colorScheme || 'indigo'; }
    get formatted() { return this.props.data?.formatted || '0'; }
    get label()     { return this.props.data?.label || ''; }
    get trendPct()  { return this.props.data?.trend_pct  ?? null; }
    get trendDir()  { return this.props.data?.trend_direction || 'up'; }
    get priorVal()  { return this.props.data?.prior_value || '—'; }

    get thresholdClass() {
        const s = this.props.data?.threshold_status;
        if (!s) return '';
        return `giga-kpi--${s}`;
    }

    get trendIcon() {
        return this.trendDir === 'up' ? 'fa-arrow-up' : 'fa-arrow-down';
    }
}
