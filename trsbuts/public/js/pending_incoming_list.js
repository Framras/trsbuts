frappe.listview_settings["TR UTS Individual Product to be Accepted"] = {
	onload(listview) {
		listview.page.add_inner_button(__("ÜTS'den Getir"), () =>
			frappe
				.call({ method: "trsbuts.api.sync_pending_incoming", freeze: true })
				.then((r) => {
					frappe.show_alert(__("{0} kayıt alındı", [r.message]));
					listview.refresh();
				})
		);
		listview.page.add_action_item(__("Almak İstemiyorum"), () => {
			const names = listview.get_checked_items(true);
			frappe.confirm(__("{0} bildirim 'almak istemiyorum' olarak işaretlensin mi?", [names.length]), () =>
				Promise.all(names.map((name) => frappe.call("trsbuts.api.decline_incoming", { name }))).then(() =>
					listview.refresh()
				)
			);
		});
	},
};
