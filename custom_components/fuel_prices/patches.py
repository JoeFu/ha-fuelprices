"""Runtime fixes for bugs in the pyfuelprices library.

Each fix checks whether the installed library still has the bug and only
applies itself if it does, so it stops doing anything once the library is
fixed upstream.
"""

from __future__ import annotations

import logging

from pyfuelprices.fuel_locations import Fuel

_LOGGER = logging.getLogger(__name__)

# FuelSnoop prices are in cents; this value marks a fuel the station does not sell.
FUELSNOOP_UNAVAILABLE_PRICE = 999


def _fuelsnoop_parse_fuels(self, fuels: dict) -> list[Fuel]:
    """Parse FuelSnoop prices, keeping every fuel that has a usable price."""
    output = []
    for fuel_type, fuel in (fuels or {}).items():
        price = fuel.get("price") if isinstance(fuel, dict) else None
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            continue  # no price, or not a number
        if price <= 0 or price > FUELSNOOP_UNAVAILABLE_PRICE:
            continue  # not sold at this station
        output.append(Fuel(fuel_type=fuel_type, cost=round(price / 100, 4), props=fuel))
    return output


def _patch_fuelsnoop_prices() -> None:
    """Fix FuelSnoop dropping every price.

    pyfuelprices 2026.10 skips a fuel unless its price is both a float and an
    int, which no number is, so every FuelSnoop station has no prices.
    """
    try:
        from pyfuelprices.sources.australia.fuelsnoop import FuelSnoopSource
    except ImportError:
        return
    original = FuelSnoopSource.parse_fuels
    if getattr(original, "_fuel_prices_patched", False):
        return
    try:
        still_broken = not original(None, {"U91": {"price": 150.0}})
    except Exception:  # noqa: BLE001 - unknown upstream change, leave it alone
        return
    if not still_broken:
        return
    _fuelsnoop_parse_fuels._fuel_prices_patched = True
    FuelSnoopSource.parse_fuels = _fuelsnoop_parse_fuels
    _LOGGER.debug("Applied fix for FuelSnoop prices being dropped")


def apply_patches() -> None:
    """Apply all library fixes that are still needed."""
    _patch_fuelsnoop_prices()
