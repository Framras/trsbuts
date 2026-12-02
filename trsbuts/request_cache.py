"""Per-request caches on frappe.local (Frappe v16's Local object has no __dict__)."""

import frappe


def request_cache(key: str) -> dict:
	cache = getattr(frappe.local, key, None)
	if cache is None:
		cache = {}
		setattr(frappe.local, key, cache)
	return cache


def clear_request_cache(*keys: str) -> None:
	for key in keys:
		setattr(frappe.local, key, None)
