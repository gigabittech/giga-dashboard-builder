/** @odoo-module **/
/**
 * GigaDashboardStore — Reactive state store for the dashboard canvas.
 * Provides centralized state so all components stay in sync atomically.
 */

import { reactive } from "@odoo/owl";
import { rpc } from "@web/core/network/rpc";

const LAYOUT_SAVE_DEBOUNCE = 2000; // ms

export class GigaDashboardStore {
    constructor(dashboardId) {
        this.dashboardId = dashboardId;
        this._layoutSaveTimer = null;
        this._refreshTimers = {};

        this.state = reactive({
            // Dashboard metadata
            dashboard: null,
            isLoading: true,
            loadError: null,

            // Widget data cache: { [widgetId]: { data, loading, error, updatedAt } }
            widgetData: {},

            // Layout: [{ widget_id, x, y, w, h }]
            layout: [],

            // UI state
            isEditMode: false,
            isSavingLayout: false,

            // Date filter
            dateFilter: {
                preset: 'this_month',
                from: null,
                to: null,
                label: 'This Month',
            },

            // Settings (loaded from server)
            settings: {
                enableExport: true,
                enableFullscreen: true,
                autoRefresh: 0,
            },
        });
    }

    // =========================================================================
    // Initialization
    // =========================================================================

    async load() {
        try {
            this.state.isLoading = true;
            this.state.loadError = null;

            // Load dashboard structure + settings in parallel
            const [dashData, settings] = await Promise.all([
                rpc('/giga_dashboard/load_dashboard', { dashboard_id: this.dashboardId }),
                rpc('/giga_dashboard/settings', {}),
            ]);

            if (dashData.error) {
                this.state.loadError = dashData.message || 'Failed to load dashboard';
                return;
            }

            this.state.dashboard = dashData;
            this.state.layout = dashData.layout || [];
            this.state.settings = {
                enableExport: settings.enable_export !== false,
                enableFullscreen: settings.enable_fullscreen !== false,
                autoRefresh: settings.auto_refresh || 0,
            };

            // Initialize widget data cache slots
            for (const widget of dashData.widgets || []) {
                this.state.widgetData[widget.id] = {
                    data: null,
                    loading: true,
                    error: null,
                    updatedAt: null,
                };
            }

            this.state.isLoading = false;

            // Fetch all widget data (batch call)
            await this._fetchAllWidgetData();

            // Start auto-refresh if configured
            if (this.state.settings.autoRefresh > 0) {
                this._startAutoRefresh();
            }

        } catch (e) {
            this.state.loadError = e.message || 'Unknown error';
            this.state.isLoading = false;
        }
    }

    // =========================================================================
    // Widget Data
    // =========================================================================

    async _fetchAllWidgetData() {
        const widgets = this.state.dashboard?.widgets || [];
        if (!widgets.length) return;

        const widgetIds = widgets.map(w => w.id);
        const { from, to } = this._resolveDateFilter();

        try {
            const results = await rpc('/giga_dashboard/batch_widget_data', {
                widget_ids: widgetIds,
                date_from: from,
                date_to: to,
            });

            for (const [idStr, data] of Object.entries(results)) {
                const id = parseInt(idStr);
                this.state.widgetData[id] = {
                    data: data.error ? null : data,
                    loading: false,
                    error: data.error ? (data.message || data.error) : null,
                    updatedAt: new Date(),
                };
            }
        } catch (e) {
            // Mark all as errored
            for (const id of widgetIds) {
                if (this.state.widgetData[id]) {
                    this.state.widgetData[id].loading = false;
                    this.state.widgetData[id].error = e.message;
                }
            }
        }
    }

    async refreshWidget(widgetId) {
        if (!this.state.widgetData[widgetId]) {
            this.state.widgetData[widgetId] = { data: null, loading: true, error: null, updatedAt: null };
        } else {
            this.state.widgetData[widgetId] = {
                ...this.state.widgetData[widgetId],
                loading: true,
            };
        }

        const { from, to } = this._resolveDateFilter();

        try {
            const data = await rpc('/giga_dashboard/widget_data', {
                widget_id: widgetId,
                date_from: from,
                date_to: to,
            });
            this.state.widgetData[widgetId] = {
                data: data.error ? null : data,
                loading: false,
                error: data.error ? (data.message || data.error) : null,
                updatedAt: new Date(),
            };
        } catch (e) {
            this.state.widgetData[widgetId] = {
                data: null,
                loading: false,
                error: e.message,
                updatedAt: new Date(),
            };
        }
    }

    async refreshAll() {
        await this._fetchAllWidgetData();
    }

    // =========================================================================
    // Date Filter
    // =========================================================================

    setDateFilter(filter) {
        this.state.dateFilter = filter;
        this.refreshAll();
    }

    _resolveDateFilter() {
        const f = this.state.dateFilter;
        if (f.preset === 'custom') {
            return { from: f.from, to: f.to };
        }
        return this._presetToDates(f.preset);
    }

    _presetToDates(preset) {
        const today = new Date();
        const fmt = d => d.toISOString().split('T')[0];

        const startOfWeek = d => {
            const day = new Date(d);
            day.setDate(d.getDate() - d.getDay() + 1);
            return day;
        };
        const startOfMonth = d => new Date(d.getFullYear(), d.getMonth(), 1);
        const startOfQuarter = d => {
            const q = Math.floor(d.getMonth() / 3);
            return new Date(d.getFullYear(), q * 3, 1);
        };
        const startOfYear = d => new Date(d.getFullYear(), 0, 1);

        switch (preset) {
            case 'today':
                return { from: fmt(today), to: fmt(today) };
            case 'yesterday': {
                const y = new Date(today); y.setDate(today.getDate() - 1);
                return { from: fmt(y), to: fmt(y) };
            }
            case 'this_week': {
                return { from: fmt(startOfWeek(today)), to: fmt(today) };
            }
            case 'last_week': {
                const end = new Date(startOfWeek(today)); end.setDate(end.getDate() - 1);
                const start = new Date(end); start.setDate(end.getDate() - 6);
                return { from: fmt(start), to: fmt(end) };
            }
            case 'this_month':
                return { from: fmt(startOfMonth(today)), to: fmt(today) };
            case 'last_month': {
                const end = new Date(today.getFullYear(), today.getMonth(), 0);
                const start = new Date(end.getFullYear(), end.getMonth(), 1);
                return { from: fmt(start), to: fmt(end) };
            }
            case 'this_quarter':
                return { from: fmt(startOfQuarter(today)), to: fmt(today) };
            case 'last_quarter': {
                const qs = startOfQuarter(today);
                const end = new Date(qs); end.setDate(end.getDate() - 1);
                const start = startOfQuarter(end);
                return { from: fmt(start), to: fmt(end) };
            }
            case 'this_year':
                return { from: fmt(startOfYear(today)), to: fmt(today) };
            case 'last_year': {
                const start = new Date(today.getFullYear() - 1, 0, 1);
                const end = new Date(today.getFullYear() - 1, 11, 31);
                return { from: fmt(start), to: fmt(end) };
            }
            default:
                return { from: null, to: null };
        }
    }

    // =========================================================================
    // Layout Management
    // =========================================================================

    setLayout(layout) {
        this.state.layout = layout;
        this._debounceSaveLayout();
    }

    _debounceSaveLayout() {
        if (this._layoutSaveTimer) clearTimeout(this._layoutSaveTimer);
        this._layoutSaveTimer = setTimeout(() => this._saveLayout(), LAYOUT_SAVE_DEBOUNCE);
    }

    async _saveLayout() {
        this.state.isSavingLayout = true;
        try {
            await rpc('/giga_dashboard/save_layout', {
                dashboard_id: this.dashboardId,
                layout_json: this.state.layout,
            });
        } catch (e) {
            console.error('Layout save failed:', e);
        } finally {
            this.state.isSavingLayout = false;
        }
    }

    // =========================================================================
    // Edit Mode
    // =========================================================================

    toggleEditMode() {
        this.state.isEditMode = !this.state.isEditMode;
    }

    setEditMode(val) {
        this.state.isEditMode = val;
    }

    // =========================================================================
    // Widget Mutations
    // =========================================================================

    async addWidget(dashboardId, widgetVals) {
        const result = await rpc('/giga_dashboard/create_widget', {
            dashboard_id: dashboardId,
            widget_vals: widgetVals,
        });
        if (result.success) {
            // Reload full dashboard to get updated widget list
            await this.load();
        }
        return result;
    }

    async deleteWidget(widgetId) {
        await rpc('/giga_dashboard/delete_widget', { widget_id: widgetId });
        // Remove from layout
        this.state.layout = this.state.layout.filter(l => l.widget_id !== widgetId);
        // Remove from cache
        delete this.state.widgetData[widgetId];
        // Remove from widget list
        if (this.state.dashboard) {
            this.state.dashboard.widgets = this.state.dashboard.widgets.filter(w => w.id !== widgetId);
        }
        this._saveLayout();
    }

    async duplicateWidget(widgetId) {
        const result = await rpc('/giga_dashboard/duplicate_widget', { widget_id: widgetId });
        if (result.success) {
            await this.load();
        }
        return result;
    }

    // =========================================================================
    // Auto-Refresh
    // =========================================================================

    _startAutoRefresh() {
        const interval = this.state.settings.autoRefresh * 1000;
        this._autoRefreshTimer = setInterval(() => this.refreshAll(), interval);
    }

    destroy() {
        if (this._layoutSaveTimer) clearTimeout(this._layoutSaveTimer);
        if (this._autoRefreshTimer) clearInterval(this._autoRefreshTimer);
        // Force-save any pending layout
        if (this.state.layout.length) this._saveLayout();
    }

    // =========================================================================
    // Helpers
    // =========================================================================

    getWidget(widgetId) {
        return this.state.dashboard?.widgets?.find(w => w.id === widgetId);
    }

    getWidgetDataState(widgetId) {
        return this.state.widgetData[widgetId] || { data: null, loading: true, error: null };
    }
}
