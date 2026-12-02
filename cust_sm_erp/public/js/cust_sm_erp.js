// Keep all navigation inside the cust_sm_erp Dock rail when operating in S M Industries.
(() => {
	function patchSidebarContainment() {
		const Sidebar = frappe?.ui?.Sidebar;
		if (!Sidebar || Sidebar.prototype.__cust_sm_erp_patched) return;
		Sidebar.prototype.__cust_sm_erp_patched = true;

		const isSmShell = (shell) =>
			Boolean(shell && frappe.boot?.module_sidebars?.[shell]?.app === "cust_sm_erp");

		const findSmShellForRoute = function (route) {
			const entity = this.entity_from_route(route);
			if (!entity) return null;
			const kind = this.link_type_from_route(route);
			const candidates = this.get_modules_linking(entity, kind).filter(isSmShell);
			if (!candidates.length) return null;
			// Prefer the currently active shell if it lists the entity; otherwise pick the most specific SM sidebar.
			if (this.current_module && candidates.includes(this.current_module)) {
				return this.current_module;
			}
			const deptMatch = candidates.find((m) => m !== "S M Industries");
			return deptMatch || candidates[0];
		};

		const origCanonical = Sidebar.prototype.canonical_shell_for;
		Sidebar.prototype.canonical_shell_for = function (route, entity = null) {
			if (isSmShell(this.current_module) || isSmShell(frappe.router?.current_shell)) {
				const smShell = findSmShellForRoute.call(this, route);
				if (smShell) return smShell;
			}
			return origCanonical.call(this, route, entity);
		};
	}

	if (window.frappe?.ui?.Sidebar) {
		patchSidebarContainment();
	} else {
		document.addEventListener("DOMContentLoaded", patchSidebarContainment);
	}
})();
