"""
================================================================================
File: utils/constants/form_fields.py
Purpose: Form field, input sizing, and coils-per-pole UI constants.
Version: 0.1.4
================================================================================
"""

FORM_INPUT_HEIGHT = 18
FORM_SPACING = 0
FORM_SECTION_PADDING = 2
FORM_HEADER_HEIGHT = 32
FORM_BUTTON_HEIGHT = 34

FORM_LABEL_HEIGHT = 9
FORM_LABEL_FONT = '10sp'
FORM_INPUT_FONT = '12sp'
FORM_TITLE_FONT = '11sp'
FORM_HEADER_FONT = '13sp'

# Backward-compatible aliases for legacy imports
PROJECT_SETUP_INPUT_HEIGHT = FORM_INPUT_HEIGHT
PROJECT_SETUP_SPACING = FORM_SPACING
PROJECT_SETUP_SECTION_PADDING = FORM_SECTION_PADDING
PROJECT_SETUP_HEADER_HEIGHT = FORM_HEADER_HEIGHT
PROJECT_SETUP_BUTTON_HEIGHT = FORM_BUTTON_HEIGHT
PROJECT_SETUP_LABEL_HEIGHT = FORM_LABEL_HEIGHT
PROJECT_SETUP_LABEL_FONT = FORM_LABEL_FONT
PROJECT_SETUP_INPUT_FONT = FORM_INPUT_FONT
PROJECT_SETUP_TITLE_FONT = FORM_TITLE_FONT
PROJECT_SETUP_HEADER_FONT = FORM_HEADER_FONT

COILS_PER_POLE_MAX_SLOTS = 6
COILS_PER_POLE_INPUT_HEIGHT = 40
COILS_PER_POLE_INPUT_FONT = '16sp'
COILS_PER_POLE_LABEL_FONT = '11sp'

FOCUS_ORDER = [
    'name', 'power', 'conn', 'all_slots', 'poles',
    'layer', 'span_chained', 'span_concentric',
    'slot_length', 'core_diameter', 'unit',
    'wire_items', 'turns_items',
    'open', 'save', 'cancel',
]
