/** @odoo-module **/
/**
 * GigaDateFilter — OWL component for the global date filter bar.
 * 11 preset buttons + custom date picker.
 * Emits 'filter-changed' with { preset, from, to, label } payload.
 */

import { Component, useState } from "@odoo/owl";

const PRESETS = [
    { key: 'today',        label: 'Today' },
    { key: 'yesterday',    label: 'Yesterday' },
    { key: 'this_week',    label: 'This Week' },
    { key: 'last_week',    label: 'Last Week' },
    { key: 'this_month',   label: 'This Month' },
    { key: 'last_month',   label: 'Last Month' },
    { key: 'this_quarter', label: 'This Quarter' },
    { key: 'last_quarter', label: 'Last Quarter' },
    { key: 'this_year',    label: 'This Year' },
    { key: 'last_year',    label: 'Last Year' },
    { key: 'all_time',     label: 'All Time' },
    { key: 'custom',       label: 'Custom' },
];

export class GigaDateFilter extends Component {
    static template = 'giga_dashboard.DateFilter';
    static props = {
        currentFilter: { type: Object },
        onFilterChange: { type: Function },
    };

    setup() {
        this.presets = PRESETS;
        this.state = useState({
            showCustom: this.props.currentFilter.preset === 'custom',
            customFrom: this.props.currentFilter.from || '',
            customTo:   this.props.currentFilter.to   || '',
        });
    }

    selectPreset(preset) {
        if (preset.key === 'custom') {
            this.state.showCustom = true;
            return;
        }
        this.state.showCustom = false;
        this.props.onFilterChange({
            preset: preset.key,
            from: null,
            to: null,
            label: preset.label,
        });
    }

    applyCustom() {
        if (!this.state.customFrom || !this.state.customTo) return;
        const from = this.state.customFrom;
        const to   = this.state.customTo;
        this.props.onFilterChange({
            preset: 'custom',
            from,
            to,
            label: `${from} → ${to}`,
        });
    }

    isActive(presetKey) {
        return this.props.currentFilter.preset === presetKey;
    }
}
