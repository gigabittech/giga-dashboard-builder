/** @odoo-module **/
/**
 * FullscreenManager — handles fullscreen mode and auto-cycle between dashboards.
 */

export class FullscreenManager {
    constructor() {
        this._cycleTimer = null;
        this._currentIdx = 0;
        this._dashboardIds = [];
        this._onDashboardChange = null;
        this._exitListener = this._onFullscreenChange.bind(this);
    }

    enter(containerEl) {
        document.body.classList.add('giga-fullscreen-mode');
        if (containerEl.requestFullscreen) {
            containerEl.requestFullscreen().catch(() => {});
        } else if (containerEl.webkitRequestFullscreen) {
            containerEl.webkitRequestFullscreen();
        }
        document.addEventListener('fullscreenchange', this._exitListener);
        document.addEventListener('webkitfullscreenchange', this._exitListener);
    }

    exit() {
        document.body.classList.remove('giga-fullscreen-mode');
        this.stopCycle();
        if (document.fullscreenElement) {
            document.exitFullscreen?.().catch(() => {});
        } else if (document.webkitFullscreenElement) {
            document.webkitExitFullscreen?.();
        }
        document.removeEventListener('fullscreenchange', this._exitListener);
        document.removeEventListener('webkitfullscreenchange', this._exitListener);
    }

    isFullscreen() {
        return document.body.classList.contains('giga-fullscreen-mode');
    }

    toggle(containerEl) {
        if (this.isFullscreen()) {
            this.exit();
        } else {
            this.enter(containerEl);
        }
    }

    startCycle(dashboardIds, intervalSeconds, onDashboardChange) {
        if (!dashboardIds?.length) return;
        this._dashboardIds     = dashboardIds;
        this._onDashboardChange = onDashboardChange;
        this._currentIdx       = 0;
        this.stopCycle();
        this._cycleTimer = setInterval(() => {
            this._currentIdx = (this._currentIdx + 1) % this._dashboardIds.length;
            onDashboardChange(this._dashboardIds[this._currentIdx]);
        }, intervalSeconds * 1000);
    }

    stopCycle() {
        if (this._cycleTimer) {
            clearInterval(this._cycleTimer);
            this._cycleTimer = null;
        }
    }

    _onFullscreenChange() {
        // Browser ESC key exits fullscreen API — sync our class
        if (!document.fullscreenElement && !document.webkitFullscreenElement) {
            document.body.classList.remove('giga-fullscreen-mode');
            this.stopCycle();
        }
    }

    destroy() {
        this.exit();
        this.stopCycle();
    }
}
