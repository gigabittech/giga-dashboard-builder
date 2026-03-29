/** @odoo-module **/
/**
 * Widget Renderer — routes to the correct sub-component by widget_type.
 * Wraps in the standard widget cell (header + body + resize handle).
 */

import { Component, useState, useEnv } from "@odoo/owl";
import { GigaChartWidget }       from "./chart_library";
import { GigaCounterWidget }     from "./counter_widget";
import { GigaKpiCardWidget }     from "./counter_widget";
import { GigaDataTableWidget }   from "./data_table_widget";

const CHART_TYPES = new Set(['bar_chart', 'line_chart', 'pie_chart', 'doughnut_chart', 'area_chart']);

const WIDGET_TYPE_ICONS = {
    counter:       'fa-hashtag',
    kpi_card:      'fa-tachometer',
    bar_chart:     'fa-bar-chart',
    line_chart:    'fa-line-chart',
    pie_chart:     'fa-pie-chart',
    doughnut_chart:'fa-circle-o-notch',
    area_chart:    'fa-area-chart',
    data_table:    'fa-table',
};

// Time since update formatter
function timeSince(date) {
    if (!date) return '';
    const diff = Math.floor((Date.now() - date.getTime()) / 1000);
    if (diff < 60)  return 'just now';
    if (diff < 3600) return `${Math.floor(diff/60)}m ago`;
    return `${Math.floor(diff/3600)}h ago`;
}

export class GigaWidgetCell extends Component {
    static template = 'giga_dashboard.WidgetCell';
    static components = { GigaChartWidget, GigaCounterWidget, GigaKpiCardWidget, GigaDataTableWidget };
    static props = {
        widget: { type: Object },
        dataState: { type: Object },
        isEditMode: { type: Boolean },
        onDelete: { type: Function },
        onDuplicate: { type: Function },
        onRefresh: { type: Function },
    };

    setup() {
        this.state = useState({
            showNotes: false,
            showActionsMenu: false,
        });
    }

    get isChart()   { return CHART_TYPES.has(this.props.widget.widget_type); }
    get isCounter() { return this.props.widget.widget_type === 'counter'; }
    get isKpi()     { return this.props.widget.widget_type === 'kpi_card'; }
    get isTable()   { return this.props.widget.widget_type === 'data_table'; }

    get widgetIcon() {
        return WIDGET_TYPE_ICONS[this.props.widget.widget_type] || 'fa-bar-chart';
    }

    get updatedLabel() {
        return timeSince(this.props.dataState.updatedAt);
    }

    get isLoading() { return this.props.dataState.loading; }
    get hasError()  { return !!this.props.dataState.error && !this.isLoading; }
    get hasData()   { return !!this.props.dataState.data && !this.isLoading; }

    get errorType() {
        const err = this.props.dataState.error || '';
        if (err.includes('access')) return 'access';
        return 'error';
    }

    onDelete()    { this.props.onDelete(this.props.widget.id); }
    onDuplicate() { this.props.onDuplicate(this.props.widget.id); }
    onRefresh()   { this.props.onRefresh(this.props.widget.id); }

    toggleNotes() { this.state.showNotes = !this.state.showNotes; }
}
