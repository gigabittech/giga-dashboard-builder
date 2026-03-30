/** @odoo-module **/
/**
 * GigaDashboardApp — Root OWL component.
 * Mounts onto the client action 'giga_dashboard_canvas'.
 */

import {
    Component,
    useState,
    onMounted,
    onWillUnmount,
    useRef,
} from "@odoo/owl";
import { registry } from "@web/core/registry";

import { GigaDashboardStore }  from "./dashboard_store";
import { DragDropGrid }        from "./drag_drop_grid";
import { GigaWidgetCell }      from "./widget_renderer";
import { GigaWidgetWizard }    from "./widget_wizard";
import { GigaDateFilter }      from "./date_filter";
import { ExportManager }       from "./export_manager";
import { FullscreenManager }   from "./fullscreen_manager";

class GigaDashboardApp extends Component {
    static template = 'giga_dashboard.App';
    static components = { GigaWidgetCell, GigaWidgetWizard, GigaDateFilter };
    static props = {
        action: { type: Object, optional: true },
        actionStack: { type: Array, optional: true },
    };

    setup() {
        this.canvasRef  = useRef('canvas');
        this.appRef     = useRef('app');
        this.gridRef    = useRef('grid');

        // Core services
        this.exportMgr    = new ExportManager();
        this.fullscreenMgr = new FullscreenManager();

        // Get dashboard_id from action context (Odoo 19 passes action as a prop)
        const dashboardId = this.props.action?.context?.dashboard_id || null;

        this.store = new GigaDashboardStore(dashboardId);

        this.ui = useState({
            showWizard:     false,
            showExportMenu: false,
            toasts:         [],
        });

        this.grid = null;

        onMounted(async () => {
            await this.store.load();
            this._initGrid();
        });

        onWillUnmount(() => {
            this.store.destroy();
            this.grid?.destroy();
            this.fullscreenMgr.destroy();
        });
    }

    // =========================================================================
    // Grid Initialization
    // =========================================================================

    _initGrid() {
        const gridEl = this.gridRef.el;
        if (!gridEl) return;

        this.grid = new DragDropGrid(gridEl, {
            onLayoutChange: (layout) => this.store.setLayout(layout),
        });

        if (this.store.state.layout?.length) {
            this.grid.setLayout(this.store.state.layout);
        }
    }

    // =========================================================================
    // Computed
    // =========================================================================

    get dashboard()  { return this.store.state.dashboard; }
    get isLoading()  { return this.store.state.isLoading; }
    get isEditMode() { return this.store.state.isEditMode; }
    get isSaving()   { return this.store.state.isSavingLayout; }
    get hasWidgets() { return (this.dashboard?.widgets?.length || 0) > 0; }
    get widgets()    { return this.dashboard?.widgets || []; }
    get isTemplate() { return this.dashboard?.is_template; }

    getDataState(widgetId) {
        return this.store.getWidgetDataState(widgetId);
    }

    getGridClass() {
        return 'giga-grid' + (this.isEditMode ? ' giga-grid--edit-mode' : '');
    }

    // =========================================================================
    // Toolbar Actions
    // =========================================================================

    toggleEditMode() {
        this.store.toggleEditMode();
        if (!this.isEditMode && this.grid) {
            // Exiting edit mode — force layout save
            this.store._saveLayout();
        }
    }

    async refreshAll() {
        await this.store.refreshAll();
        this._toast('Dashboard refreshed', 'success');
    }

    async exportPDF() {
        this.ui.showExportMenu = false;
        const ok = await this.exportMgr.exportPDF(
            this.canvasRef.el,
            this.dashboard?.name || 'dashboard',
        );
        this._toast(ok ? 'PDF exported!' : 'PDF export failed', ok ? 'success' : 'error');
    }

    async exportPNG() {
        this.ui.showExportMenu = false;
        const ok = await this.exportMgr.exportPNG(
            this.canvasRef.el,
            this.dashboard?.name || 'dashboard',
        );
        this._toast(ok ? 'PNG exported!' : 'PNG export failed', ok ? 'success' : 'error');
    }

    toggleFullscreen() {
        this.fullscreenMgr.toggle(this.appRef.el);
    }

    // =========================================================================
    // Widget Actions
    // =========================================================================

    openWizard() {
        this.ui.showWizard = true;
    }

    closeWizard() {
        this.ui.showWizard = false;
    }

    async onWidgetCreated(widgetId) {
        this.ui.showWizard = false;
        await this.store.load();   // Reload to get new widget
        if (this.grid) {
            this.grid.addWidget(widgetId);
        }
        this._toast('Widget added! ✓', 'success');
    }

    async deleteWidget(widgetId) {
        if (!confirm('Remove this widget?')) return;
        await this.store.deleteWidget(widgetId);
        this.grid?.removeWidget(widgetId);
        this._toast('Widget removed', 'info');
    }

    async duplicateWidget(widgetId) {
        await this.store.duplicateWidget(widgetId);
        this._toast('Widget duplicated ✓', 'success');
    }

    async refreshWidget(widgetId) {
        await this.store.refreshWidget(widgetId);
    }

    onDateFilterChange(filter) {
        this.store.setDateFilter(filter);
    }

    // =========================================================================
    // Toasts
    // =========================================================================

    _toast(message, type = 'info', duration = 3000) {
        const id = Date.now();
        this.ui.toasts.push({ id, message, type });
        setTimeout(() => {
            this.ui.toasts = this.ui.toasts.filter(t => t.id !== id);
        }, duration);
    }
}

// Register as Odoo client action
registry.category("actions").add("giga_dashboard_canvas", {
    Component: GigaDashboardApp
});
