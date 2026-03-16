"""Centralized application styles - Catppuccin Mocha theme with modern polish."""

# Catppuccin Mocha color palette
COLORS = {
    'base': '#1e1e2e',
    'mantle': '#181825',
    'crust': '#11111b',
    'surface0': '#313244',
    'surface1': '#45475a',
    'surface2': '#585b70',
    'overlay0': '#6c7086',
    'overlay1': '#7f849c',
    'overlay2': '#9399b2',
    'subtext0': '#a6adc8',
    'subtext1': '#bac2de',
    'text': '#cdd6f4',
    'lavender': '#b4befe',
    'blue': '#89b4fa',
    'sapphire': '#74c7ec',
    'sky': '#89dceb',
    'teal': '#94e2d5',
    'green': '#a6e3a1',
    'yellow': '#f9e2af',
    'peach': '#fab387',
    'maroon': '#eba0ac',
    'red': '#f38ba8',
    'mauve': '#cba6f7',
    'pink': '#f5c2e7',
    'flamingo': '#f2cdcd',
    'rosewater': '#f5e0dc',
}

# Main application stylesheet
MAIN_STYLESHEET = f"""
/* ===== Global Styles ===== */
QMainWindow {{
    background-color: {COLORS['base']};
}}

QWidget {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}}

/* ===== Menu Bar ===== */
QMenuBar {{
    background-color: {COLORS['mantle']};
    color: {COLORS['text']};
    padding: 4px;
    border-bottom: 1px solid {COLORS['surface0']};
}}

QMenuBar::item {{
    background-color: transparent;
    padding: 6px 12px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: {COLORS['surface0']};
}}

QMenuBar::item:pressed {{
    background-color: {COLORS['surface1']};
}}

QMenu {{
    background-color: {COLORS['base']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['surface0']};
    border-radius: 6px;
    padding: 4px;
}}

QMenu::item {{
    padding: 8px 24px 8px 12px;
    border-radius: 4px;
    margin: 2px;
}}

QMenu::item:selected {{
    background-color: {COLORS['surface0']};
}}

QMenu::separator {{
    height: 1px;
    background: {COLORS['surface0']};
    margin: 4px 8px;
}}

/* ===== Buttons ===== */
QPushButton {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {COLORS['surface1']};
    border-color: {COLORS['surface2']};
}}

QPushButton:pressed {{
    background-color: {COLORS['surface2']};
}}

QPushButton:disabled {{
    color: {COLORS['surface2']};
    border-color: {COLORS['surface0']};
    background-color: {COLORS['mantle']};
}}

/* Primary button variant */
QPushButton#primaryButton {{
    background-color: {COLORS['blue']};
    color: #000000;
    border: none;
    font-weight: 600;
    padding: 10px 12px;
}}

QPushButton#primaryButton:hover {{
    background-color: {COLORS['lavender']};
    color: #000000;
}}

QPushButton#primaryButton:pressed {{
    background-color: #7ea4f0;
    color: #000000;
}}

/* Success button variant */
QPushButton#successButton {{
    background-color: {COLORS['green']};
    color: #000000;
    border: none;
    font-weight: 600;
    padding: 10px 12px;
}}

QPushButton#successButton:hover {{
    background-color: #c0f0bd;
    color: #000000;
}}

QPushButton#successButton:pressed {{
    background-color: #8fd68b;
    color: #000000;
}}

/* Danger button variant */
QPushButton#dangerButton {{
    background-color: {COLORS['red']};
    color: {COLORS['mantle']};
    border: none;
    font-weight: 600;
}}

QPushButton#dangerButton:hover {{
    background-color: #f5a8c0;
}}

/* ===== Input Fields ===== */
QLineEdit {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 2px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: {COLORS['blue']};
}}

QLineEdit:focus {{
    border-color: {COLORS['blue']};
    background-color: {COLORS['base']};
}}

QLineEdit:disabled {{
    color: {COLORS['overlay0']};
    background-color: {COLORS['mantle']};
}}

QLineEdit::placeholder {{
    color: {COLORS['overlay0']};
}}

/* ===== Combo Boxes ===== */
QComboBox {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 2px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    min-height: 20px;
}}

QComboBox:hover {{
    border-color: {COLORS['surface2']};
}}

QComboBox:focus {{
    border-color: {COLORS['blue']};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {COLORS['text']};
    margin-right: 6px;
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 4px;
    selection-background-color: {COLORS['surface1']};
    outline: none;
}}

QComboBox QAbstractItemView::item {{
    padding: 6px 12px;
    border-radius: 4px;
    margin: 2px;
}}

QComboBox QAbstractItemView::item:hover {{
    background-color: {COLORS['surface1']};
}}

QComboBox QAbstractItemView::item:selected {{
    background-color: {COLORS['blue']};
    color: {COLORS['crust']};
}}

/* ===== Labels ===== */
QLabel {{
    color: {COLORS['text']};
}}

/* ===== Scroll Areas ===== */
QScrollArea {{
    border: none;
    background-color: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {COLORS['surface1']};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLORS['surface2']};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
}}

QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    background: none;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background: {COLORS['surface1']};
    border-radius: 5px;
    min-width: 30px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {COLORS['surface2']};
}}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0;
    background: none;
}}

/* ===== Tab Widget ===== */
QTabWidget::pane {{
    border: none;
    background-color: {COLORS['base']};
}}

QTabBar::tab {{
    background-color: transparent;
    color: {COLORS['overlay0']};
    padding: 10px 20px;
    font-size: 13px;
    font-weight: 500;
    border: none;
    border-bottom: 2px solid transparent;
    margin-right: 4px;
}}

QTabBar::tab:hover {{
    color: {COLORS['subtext0']};
    background-color: {COLORS['surface0']};
    border-bottom-color: {COLORS['surface1']};
}}

QTabBar::tab:selected {{
    color: {COLORS['text']};
    border-bottom-color: {COLORS['blue']};
}}

/* ===== Frames ===== */
QFrame[frameShape="4"],  /* VLine */
QFrame[frameShape="5"] {{  /* HLine */
    color: {COLORS['surface0']};
}}

/* ===== Tooltips ===== */
QToolTip {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['surface1']};
    border-radius: 4px;
    padding: 6px 8px;
    font-size: 12px;
}}

/* ===== Dialogs ===== */
QDialog {{
    background-color: {COLORS['base']};
}}

QDialogButtonBox QPushButton {{
    min-width: 80px;
}}

/* ===== Text Edit ===== */
QTextEdit {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 2px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 8px;
    selection-background-color: {COLORS['blue']};
}}

QTextEdit:focus {{
    border-color: {COLORS['blue']};
}}

/* ===== Spin Box ===== */
QSpinBox {{
    background-color: {COLORS['surface0']};
    color: {COLORS['text']};
    border: 2px solid {COLORS['surface1']};
    border-radius: 6px;
    padding: 6px 8px;
}}

QSpinBox:focus {{
    border-color: {COLORS['blue']};
}}

QSpinBox::up-button, QSpinBox::down-button {{
    background-color: transparent;
    border: none;
    width: 16px;
}}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background-color: {COLORS['surface1']};
}}

/* ===== Check Box ===== */
QCheckBox {{
    color: {COLORS['text']};
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {COLORS['surface1']};
    border-radius: 4px;
    background-color: {COLORS['surface0']};
}}

QCheckBox::indicator:hover {{
    border-color: {COLORS['blue']};
}}

QCheckBox::indicator:checked {{
    background-color: {COLORS['blue']};
    border-color: {COLORS['blue']};
}}

/* ===== Radio Button ===== */
QRadioButton {{
    color: {COLORS['text']};
    spacing: 8px;
}}

QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {COLORS['surface1']};
    border-radius: 9px;
    background-color: {COLORS['surface0']};
}}

QRadioButton::indicator:hover {{
    border-color: {COLORS['blue']};
}}

QRadioButton::indicator:checked {{
    background-color: {COLORS['blue']};
    border-color: {COLORS['blue']};
}}

/* ===== Progress Bar ===== */
QProgressBar {{
    background-color: {COLORS['surface0']};
    border: none;
    border-radius: 4px;
    text-align: center;
    color: {COLORS['text']};
    height: 8px;
}}

QProgressBar::chunk {{
    background-color: {COLORS['blue']};
    border-radius: 4px;
}}
"""


# Component-specific styles that override the main stylesheet
def get_session_panel_style():
    """Styles for the session control panel."""
    return f"""
        QWidget {{
            background-color: {COLORS['mantle']};
        }}

        QLabel#title {{
            color: {COLORS['text']};
            font-size: 16px;
            font-weight: 600;
        }}

        QLabel#sectionLabel {{
            color: {COLORS['subtext0']};
            font-size: 11px;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
    """


def get_item_card_style(is_highlighted=False):
    """Styles for item cards with optional highlight."""
    border_color = COLORS['blue'] if is_highlighted else COLORS['surface0']
    return f"""
        QFrame#itemCard {{
            background-color: {COLORS['surface0']};
            border: 1px solid {border_color};
            border-radius: 8px;
            padding: 12px;
            margin: 2px 4px;
        }}

        QFrame#itemCard:hover {{
            border-color: {COLORS['surface1']};
            background-color: {COLORS['surface1']};
        }}
    """


def get_research_card_style(is_best_price=False):
    """Styles for research result cards."""
    border_color = COLORS['green'] if is_best_price else COLORS['surface0']
    return f"""
        QFrame#researchCard {{
            background-color: {COLORS['surface0']};
            border: 2px solid {border_color};
            border-radius: 8px;
            padding: 14px;
            margin: 4px;
        }}

        QFrame#researchCard:hover {{
            border-color: {COLORS['surface1'] if not is_best_price else COLORS['green']};
            background-color: {COLORS['surface1']};
        }}
    """


def get_status_indicator_style(status='inactive'):
    """Get color for status indicators (connected/disconnected/active/paused)."""
    colors = {
        'active': COLORS['green'],
        'connected': COLORS['green'],
        'disconnected': COLORS['red'],
        'paused': COLORS['peach'],
        'muted': COLORS['red'],
        'inactive': COLORS['overlay0'],
    }
    return colors.get(status, COLORS['overlay0'])
