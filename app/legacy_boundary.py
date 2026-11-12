"""Quarantine legacy runtime before configuration, secrets or effects are imported.

This is containment, not remediation of the retained legacy source. There is no
environment switch: supported product services use their own explicit authorities.
"""
from typing import NoReturn


class LegacyPathDenied(RuntimeError):
    code = 'LEGACY_PATH_DISABLED'

    def __init__(self) -> None:
        super().__init__('LEGACY_PATH_DISABLED: use app.product_cli or app.operator_console')


def deny_legacy() -> NoReturn:
    raise LegacyPathDenied()
