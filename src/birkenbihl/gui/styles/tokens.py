"""Design tokens: the few numbers and colours every widget shares.

Spacing follows a 4-px grid, radii grow with the element size, and colours come in one light and one dark set
with the same roles. Widgets never hard-code pixel or colour values; they use these tokens or the QSS that is
generated from them (see `theme.py`).
"""

from dataclasses import dataclass


class Spacing:
    """Spacing scale in pixels (4-px grid)."""

    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 24


class Radius:
    """Corner radii in pixels: small controls, cards, the window-level surfaces."""

    SM = 4
    MD = 8
    LG = 12


class FontSize:
    """Point sizes: one body size, one small (muted) size, one for titles."""

    SMALL = 9
    BODY = 11
    LARGE = 14
    TITLE = 18


@dataclass(frozen=True)
class SchemeColors:
    """Colour roles of one colour scheme.

    Grey surfaces step from the window (darkest/lightest) over the sidebar to the card, so cards read as raised
    without shadows. One accent colour marks the primary action and selection; warning and error exist only for
    the status of an alignment and never fill a whole surface.
    """

    window: str
    sidebar: str
    card: str
    card_hover: str
    border: str
    text: str
    text_muted: str
    accent: str
    accent_text: str
    accent_soft: str
    warning: str
    warning_soft: str
    error: str
    error_soft: str
    success: str


LIGHT = SchemeColors(
    window="#f3f4f6",
    sidebar="#e9eaee",
    card="#ffffff",
    card_hover="#f6f7f9",
    border="#d7d9de",
    text="#1f2328",
    text_muted="#6b7280",
    accent="#2563eb",
    accent_text="#ffffff",
    accent_soft="#dbe7fd",
    warning="#b45309",
    warning_soft="#fdf0dc",
    error="#b91c1c",
    error_soft="#fde4e4",
    success="#15803d",
)

DARK = SchemeColors(
    window="#17191d",
    sidebar="#1e2126",
    card="#272a30",
    card_hover="#2e3239",
    border="#3a3f47",
    text="#e6e7ea",
    text_muted="#9aa1ab",
    accent="#60a5fa",
    accent_text="#0b1220",
    accent_soft="#1e3a5f",
    warning="#f6ad55",
    warning_soft="#3b2a12",
    error="#f87171",
    error_soft="#3f1d1d",
    success="#4ade80",
)
