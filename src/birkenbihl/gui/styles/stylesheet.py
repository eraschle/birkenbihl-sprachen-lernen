"""Application stylesheet generated from the design tokens.

Widgets are addressed by object name or by dynamic properties (`role`, `state`, `tone`, ...), never by
widget-local stylesheets, so one scheme change restyles everything. `theme.set_state()` changes a property and
repolishes the widget.
"""

from birkenbihl.gui.styles.tokens import FontSize, Radius, SchemeColors, Spacing

_TEMPLATE = """
QWidget {{
    font-size: {body}pt;
    color: {text};
}}
QMainWindow, QDialog {{
    background: {window};
}}
QToolTip {{
    background: {text};
    color: {window};
    border: none;
    padding: {xs}px {sm}px;
    border-radius: {r_sm}px;
}}
QMenuBar {{
    background: {window};
    border-bottom: 1px solid {border};
}}
QMenuBar::item {{
    padding: {xs}px {md}px;
    background: transparent;
}}
QMenuBar::item:selected, QMenu::item:selected {{
    background: {accent_soft};
    border-radius: {r_sm}px;
}}
QMenu {{
    background: {card};
    border: 1px solid {border};
    border-radius: {r_md}px;
    padding: {xs}px;
}}
QMenu::item {{
    padding: {sm}px {lg}px;
    border-radius: {r_sm}px;
}}

/* --- Surfaces -------------------------------------------------------------- */
QWidget#sidebar {{
    background: {sidebar};
    border-right: 1px solid {border};
}}
QFrame[role="card"] {{
    background: {card};
    border: 1px solid {border};
    border-radius: {r_md}px;
}}
QFrame#audioBar {{
    background: {sidebar};
    border-top: 1px solid {border};
}}
QFrame#toast {{
    background: {text};
    border-radius: {r_md}px;
}}
QFrame#toast QLabel {{
    color: {window};
}}
QFrame#toast QPushButton {{
    background: transparent;
    color: {accent};
    border: none;
    font-weight: 600;
}}

/* --- Text ------------------------------------------------------------------ */
QLabel[role="title"] {{
    font-size: {title}pt;
    font-weight: 600;
}}
QLabel[role="heading"] {{
    font-size: {large}pt;
    font-weight: 600;
}}
QLabel[role="muted"] {{
    color: {text_muted};
}}
QLabel[role="small"] {{
    color: {text_muted};
    font-size: {small}pt;
}}
QLabel[role="badge"] {{
    font-size: {small}pt;
    font-weight: 600;
    padding: 1px {sm}px;
    border-radius: {r_md}px;
    background: {accent_soft};
    color: {accent};
}}
QLabel[role="badge"][tone="warning"] {{
    background: {warning_soft};
    color: {warning};
}}
QLabel[role="badge"][tone="error"] {{
    background: {error_soft};
    color: {error};
}}
QLabel[role="status"][tone="error"] {{
    color: {error};
}}
QLabel[role="status"][tone="success"] {{
    color: {success};
}}

/* --- Controls -------------------------------------------------------------- */
QPushButton, QToolButton {{
    background: {card};
    color: {text};
    border: 1px solid {border};
    border-radius: {r_sm}px;
    padding: {xs}px {md}px;
    min-height: 24px;
}}
QPushButton:hover, QToolButton:hover {{
    background: {card_hover};
    border-color: {text_muted};
}}
QPushButton:pressed, QToolButton:pressed, QToolButton:checked {{
    background: {accent_soft};
    border-color: {accent};
}}
QPushButton:disabled, QToolButton:disabled {{
    color: {text_muted};
    background: {window};
}}
QPushButton[role="primary"] {{
    background: {accent};
    color: {accent_text};
    border-color: {accent};
    font-weight: 600;
}}
QPushButton[role="primary"]:hover {{
    background: {accent};
    border-color: {text};
}}
QPushButton[role="primary"]:disabled {{
    background: {accent_soft};
    color: {text_muted};
    border-color: {accent_soft};
}}
QPushButton[role="quiet"], QToolButton[role="quiet"] {{
    background: transparent;
    border-color: transparent;
}}
QPushButton[role="quiet"]:hover, QToolButton[role="quiet"]:hover {{
    background: {card_hover};
}}
QToolButton::menu-indicator {{
    image: none;
    width: 0px;
}}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    background: {card};
    color: {text};
    border: 1px solid {border};
    border-radius: {r_sm}px;
    padding: {xs}px {sm}px;
    selection-background-color: {accent};
    selection-color: {accent_text};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
    border: 1px solid {accent};
}}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled {{
    color: {text_muted};
    background: {window};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: {card};
    color: {text};
    border: 1px solid {border};
    selection-background-color: {accent_soft};
    selection-color: {text};
    outline: none;
}}
QCheckBox {{
    spacing: {sm}px;
}}
QProgressBar {{
    background: {window};
    border: 1px solid {border};
    border-radius: {r_sm}px;
    text-align: center;
    min-height: 8px;
    max-height: 8px;
}}
QProgressBar::chunk {{
    background: {accent};
    border-radius: {r_sm}px;
}}
QGroupBox {{
    border: 1px solid {border};
    border-radius: {r_md}px;
    margin-top: {lg}px;
    padding-top: {sm}px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: {md}px;
    padding: 0 {xs}px;
    color: {text_muted};
}}
QSplitter::handle {{
    background: transparent;
}}
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 0;
}}
QScrollBar::handle {{
    background: {border};
    border-radius: 5px;
    min-height: 24px;
    min-width: 24px;
}}
QScrollBar::handle:hover {{
    background: {text_muted};
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    width: 0px;
    height: 0px;
}}
QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent;
}}

/* --- Lists ----------------------------------------------------------------- */
QListWidget {{
    background: {card};
    border: 1px solid {border};
    border-radius: {r_md}px;
    padding: {xs}px;
    outline: none;
}}
QListWidget::item {{
    padding: {sm}px {md}px;
    border-radius: {r_sm}px;
    margin: 1px 0;
}}
QListWidget::item:hover {{
    background: {card_hover};
}}
QListWidget::item:selected {{
    background: {accent_soft};
    color: {text};
}}
QListWidget#documentList {{
    background: transparent;
    border: none;
}}
QListWidget#documentList::item {{
    padding: {sm}px {md}px;
}}

/* --- Interlinear word blocks ------------------------------------------------ */
QLabel[role="sourceWord"] {{
    font-size: {large}pt;
    font-weight: 600;
}}
QLabel[role="targetWord"] {{
    font-size: {body}pt;
    color: {text_muted};
}}
QLabel[role="targetWord"][tone="warning"] {{
    color: {warning};
}}
QLabel[role="wordTag"] {{
    background: {card};
    border: 1px solid {border};
    border-radius: {r_sm}px;
    padding: {xs}px {sm}px;
}}
QLabel[role="wordTag"]:hover {{
    background: {card_hover};
    border-color: {text_muted};
}}
QLabel[role="wordTag"][picked="true"], QLabel[role="wordTag"]:focus {{
    border: 1px solid {accent};
    background: {accent_soft};
}}
QLabel[role="dropZone"] {{
    border: 1px dashed {border};
    border-radius: {r_sm}px;
    color: {text_muted};
    font-size: {small}pt;
}}
QLabel[role="dropZone"][highlighted="true"] {{
    border: 1px solid {accent};
    background: {accent_soft};
    color: {accent};
}}
QFrame#gridColumn {{
    background: {card};
    border: 1px solid {border};
    border-radius: {r_md}px;
}}
QFrame#gridColumn[state="flagged"] {{
    border: 1px dashed {warning};
}}
QFrame#gridColumn[state="error"] {{
    border: 1px dashed {error};
}}
QFrame#gridColumn[highlighted="true"] {{
    border: 1px solid {accent};
    background: {accent_soft};
}}
QFrame#unassignedPool {{
    background: {window};
    border: 1px dashed {border};
    border-radius: {r_md}px;
}}
QFrame#unassignedPool[highlighted="true"] {{
    border: 1px solid {accent};
    background: {accent_soft};
}}
"""


def build_stylesheet(colors: SchemeColors) -> str:
    """Fill the stylesheet template with one scheme's colours and the shared spacing tokens."""
    return _TEMPLATE.format(
        **vars(colors),
        xs=Spacing.XS,
        sm=Spacing.SM,
        md=Spacing.MD,
        lg=Spacing.LG,
        r_sm=Radius.SM,
        r_md=Radius.MD,
        small=FontSize.SMALL,
        body=FontSize.BODY,
        large=FontSize.LARGE,
        title=FontSize.TITLE,
    )
