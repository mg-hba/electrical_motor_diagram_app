"""
================================================================================
File: diagrams/motor_common/diagram_labels.py
Purpose: Slot numbers, phase labels & motor name label — reuses widgets,
         culls off-screen labels, and caps texture dims against 90x+ GL crash.
Version: 0.1.5
================================================================================
"""

from kivy.core.window import Window
from kivy.uix.label import Label

from managers.json_manager import json_manager
from diagrams.base.diagram_base import get_speed, mm_to_px

from utils.constants import (
    SLOT_NUMBER_X_SHIFT,
    SLOT_BASE_FONT_SIZE, SLOT_LABEL_WIDTH, SLOT_LABEL_HEIGHT,
    SLOT_STEP_LEVEL_0_DISPLAY, SLOT_STEP_LEVEL_1_DISPLAY,
    SLOT_STEP_LEVEL_2_DISPLAY, SLOT_STEP_EXPORT,
    ENABLE_SLOT_NUMBERS,
)

MAX_LABEL_TEX_W = 1600.0
MAX_LABEL_TEX_H = 240.0


def _screen_window_bounds(diagram):
    if diagram.width > 120 and diagram.height > 120:
        try:
            vx1, vy1 = diagram.to_window(0, 0)
            vx2, vy2 = diagram.to_window(diagram.width, diagram.height)
            return min(vx1, vx2), min(vy1, vy2), max(vx1, vx2), max(vy1, vy2)
        except Exception:
            pass
    return 0.0, 0.0, float(Window.width), float(Window.height)


def calculate_slot_numbers(diagram, level, is_export=False):
    if is_export:
        if diagram.SLOT_numbers_export_cache is not None:
            return diagram.SLOT_numbers_export_cache
    elif level in diagram.SLOT_numbers_cache:
        return diagram.SLOT_numbers_cache[level]

    all_slots = diagram.MOTOR_all_slots
    if is_export:
        step = SLOT_STEP_EXPORT
    elif level == 0:
        step = SLOT_STEP_LEVEL_0_DISPLAY
    elif level == 1:
        step = SLOT_STEP_LEVEL_1_DISPLAY
    else:
        step = SLOT_STEP_LEVEL_2_DISPLAY

    numbers = [
        slot for slot in range(1, all_slots + 1)
        if slot == 1 or slot == all_slots or (slot % step == 0)
    ]

    if is_export:
        diagram.SLOT_numbers_export_cache = numbers
    else:
        diagram.SLOT_numbers_cache[level] = numbers
    return numbers


def get_font_size_for_slot(diagram):
    return int(SLOT_BASE_FONT_SIZE * diagram.SCREEN_scale)


def rebuild_slot_labels(diagram):
    for label in diagram.SLOT_labels:
        diagram.remove_widget(label)
    diagram.SLOT_labels = []

    new_level = diagram.get_zoom_level()
    diagram.current_level = new_level
    slot_numbers = calculate_slot_numbers(diagram, new_level, is_export=False)
    if not slot_numbers:
        return
    font_size = max(8, min(48, get_font_size_for_slot(diagram)))

    for real_slot in slot_numbers:
        label = Label(
            text=str(real_slot), font_size=font_size,
            bold=True, color=[0, 0, 0, 1],
            size_hint=(None, None),
            size=(SLOT_LABEL_WIDTH, SLOT_LABEL_HEIGHT),
            halign='center', valign='middle',
        )
        diagram.add_widget(label)
        diagram.SLOT_labels.append(label)
    update_slot_labels(diagram)


def update_slot_labels(diagram):
    new_level = diagram.get_zoom_level()
    if new_level != diagram.current_level:
        rebuild_slot_labels(diagram)
        return

    slot_numbers = calculate_slot_numbers(diagram, new_level, is_export=False)
    if not slot_numbers:
        return

    if len(diagram.SLOT_labels) != len(slot_numbers):
        rebuild_slot_labels(diagram)
        return

    vx1, vy1, vx2, vy2 = _screen_window_bounds(diagram)
    _, y_screen = diagram.world_to_screen(0, diagram.GRID_y_min + 0.5)
    half_w = SLOT_LABEL_WIDTH * 0.5
    half_h = SLOT_LABEL_HEIGHT * 0.5

    if y_screen + half_h < vy1 - 40 or y_screen - half_h > vy2 + 40:
        for label in diagram.SLOT_labels:
            if label.opacity != 0:
                label.opacity = 0
        return

    font_size = max(8, min(48, get_font_size_for_slot(diagram)))
    y_pos = y_screen - half_h
    min_sx = vx1 - SLOT_LABEL_WIDTH
    max_sx = vx2 + SLOT_LABEL_WIDTH

    for index, real_slot in enumerate(slot_numbers):
        label = diagram.SLOT_labels[index]
        x_screen, _ = diagram.world_to_screen(real_slot + SLOT_NUMBER_X_SHIFT, 0)
        if x_screen < min_sx or x_screen > max_sx:
            if label.opacity != 0:
                label.opacity = 0
            continue
        if label.opacity != 1:
            label.opacity = 1
        if abs(label.font_size - font_size) > 0.5:
            label.font_size = font_size
        label.pos = (x_screen - half_w, y_pos)


def ensure_slot_labels_visible(diagram):
    if not ENABLE_SLOT_NUMBERS:
        return
    new_level = diagram.get_zoom_level()
    slot_numbers = calculate_slot_numbers(diagram, new_level, is_export=False)
    if not slot_numbers:
        return
    if len(diagram.SLOT_labels) != len(slot_numbers):
        rebuild_slot_labels(diagram)
    else:
        update_slot_labels(diagram)


def update_phase_labels(diagram):
    connection = diagram.connection
    if not connection.active or not connection.phase_endpoints:
        for lbl in diagram.PHASE_labels:
            if lbl.opacity != 0:
                lbl.opacity = 0
        return

    r_id = connection.phase_endpoints.get('R')
    u_id = connection.phase_endpoints.get('U')
    offset = max(6.0, min(28.0, diagram.GRID_cell_size_px * diagram.SCREEN_scale * 0.45))

    if len(diagram.PHASE_labels) != 2:
        for lbl in diagram.PHASE_labels:
            diagram.remove_widget(lbl)
        diagram.PHASE_labels = [
            Label(
                text='R', font_size='32sp', bold=True, color=[0.0, 0.6, 0.0, 1],
                size_hint=(None, None), size=(60, 60),
                halign='center', valign='middle',
                outline_width=3, outline_color=[0, 0, 0, 1], opacity=0,
            ),
            Label(
                text='U', font_size='32sp', bold=True, color=[0.8, 0.0, 0.0, 1],
                size_hint=(None, None), size=(60, 60),
                halign='center', valign='middle',
                outline_width=3, outline_color=[0, 0, 0, 1], opacity=0,
            ),
        ]
        for lbl in diagram.PHASE_labels:
            diagram.add_widget(lbl)

    vx1, vy1, vx2, vy2 = _screen_window_bounds(diagram)
    shift = getattr(connection, 'shift_y', 0.0)

    for idx, target_id in enumerate((r_id, u_id)):
        label = diagram.PHASE_labels[idx]
        if not target_id:
            if label.opacity != 0:
                label.opacity = 0
            continue
        x_world = y_world = None
        for wire in connection.wire_points:
            if wire.wire_id == target_id:
                x_world, y_world = wire.x, wire.y
                break
        if x_world is None:
            for junction in connection.junctions:
                if junction.junction_id == target_id:
                    x_world, y_world = junction.x, junction.y
                    break
        if x_world is None:
            if label.opacity != 0:
                label.opacity = 0
            continue

        x_screen, y_screen = diagram.world_to_screen(x_world, y_world + shift)
        px = x_screen + offset
        py = y_screen + offset
        if px + 60 < vx1 or px > vx2 or py + 60 < vy1 or py > vy2:
            if label.opacity != 0:
                label.opacity = 0
        else:
            if label.opacity != 1:
                label.opacity = 1
            label.pos = (px, py)


def get_motor_name_text(diagram):
    project_data = json_manager.project_data
    if not project_data:
        return ''
    name = project_data.get('project_name', '')
    power = project_data.get('nominal_power', '')
    slots = project_data.get('all_slots', '')
    poles = project_data.get('poles', '')
    unit = project_data.get('unit', '')
    try:
        speed = get_speed(int(poles))
    except Exception:
        speed = '---'
    return (
        str(name) + ' _ ' + str(power) + ' kW _ ' +
        str(slots) + ' slots _ ' + str(speed) + ' RPM _ ' +
        str(unit)
    )


def update_motor_name_label(diagram):
    text = get_motor_name_text(diagram) if json_manager.project_data else ''
    if not text or (not diagram._export_mode and diagram.SCREEN_scale > 8.0):
        if diagram.MOTOR_NAME_label is not None and diagram.MOTOR_NAME_label.opacity != 0:
            diagram.MOTOR_NAME_label.opacity = 0
        return

    layout = diagram._layout_mm()
    label_x_mm, label_y_mm, label_w_mm, label_h_mm = layout['motor_label']
    grid_x_mm, grid_y_mm, grid_w_mm, grid_h_mm = layout['grid']
    grid_x_px = mm_to_px(grid_x_mm)
    grid_y_px = mm_to_px(grid_y_mm)
    grid_w_px = mm_to_px(grid_w_mm)
    grid_h_px = mm_to_px(grid_h_mm)

    fx = (mm_to_px(label_x_mm) - grid_x_px) / max(grid_w_px, 0.0001)
    fy = (mm_to_px(label_y_mm) - grid_y_px) / max(grid_h_px, 0.0001)
    fw = mm_to_px(label_w_mm) / max(grid_w_px, 0.0001)
    fh = mm_to_px(label_h_mm) / max(grid_h_px, 0.0001)

    sx = (grid_x_px + fx * grid_w_px) * diagram.SCREEN_scale + diagram.SCREEN_offset_x
    sy = (grid_y_px + fy * grid_h_px) * diagram.SCREEN_scale + diagram.SCREEN_offset_y
    sw = fw * grid_w_px * diagram.SCREEN_scale
    sh = fh * grid_h_px * diagram.SCREEN_scale

    vx1, vy1, vx2, vy2 = _screen_window_bounds(diagram)
    if sx + sw < vx1 - 100 or sx > vx2 + 100 or sy + sh < vy1 - 100 or sy > vy2 + 100:
        if diagram.MOTOR_NAME_label is not None and diagram.MOTOR_NAME_label.opacity != 0:
            diagram.MOTOR_NAME_label.opacity = 0
        return

    # Cap Label size & text_size strictly below GPU max texture size (~1600x240)
    w_box = max(1.0, min(sw, MAX_LABEL_TEX_W))
    h_box = max(1.0, min(sh, MAX_LABEL_TEX_H))
    cx = sx + sw * 0.5
    cy = sy + sh * 0.5
    bx = cx - w_box * 0.5
    by = cy - h_box * 0.5

    lbl = diagram.MOTOR_NAME_label
    if lbl is None:
        lbl = Label(
            text=text, font_size='16sp', bold=True,
            color=[0, 0, 0, 1], size_hint=(None, None),
            size=(w_box, h_box), pos=(bx, by),
            halign='center', valign='middle',
            text_size=(w_box, h_box),
        )
        diagram.add_widget(lbl)
        diagram.MOTOR_NAME_label = lbl
    else:
        if lbl.text != text:
            lbl.text = text
        if abs(lbl.width - w_box) > 1.0 or abs(lbl.height - h_box) > 1.0:
            lbl.size = (w_box, h_box)
            lbl.text_size = (w_box, h_box)
        lbl.pos = (bx, by)
        if lbl.opacity != 1:
            lbl.opacity = 1


def update_labels(diagram):
    if ENABLE_SLOT_NUMBERS:
        update_slot_labels(diagram)
    update_phase_labels(diagram)
    update_motor_name_label(diagram)


def export_diagram_labels(diagram):
    from utils.constants import (
        EXPORT_SLOT_FONT_SIZE, EXPORT_SLOT_COLOR, EXPORT_SLOT_Y_OFFSET,
        EXPORT_MOTOR_LABEL_FONT_SIZE, EXPORT_MOTOR_LABEL_COLOR,
    )
    vb = diagram.vector_backend
    if not vb or not vb.is_ready():
        return

    if ENABLE_SLOT_NUMBERS:
        slot_numbers = calculate_slot_numbers(diagram, 2, is_export=True)
        for real_slot in slot_numbers:
            x_world = real_slot + SLOT_NUMBER_X_SHIFT
            y_world = diagram.GRID_y_min + EXPORT_SLOT_Y_OFFSET
            vb.text(str(real_slot), x_world, y_world,
                    EXPORT_SLOT_FONT_SIZE, EXPORT_SLOT_COLOR)

    text = get_motor_name_text(diagram)
    if text:
        layout = diagram._layout_mm()
        lx, ly, lw, lh = layout['motor_label']
        gx, gy, gw, gh = layout['grid']
        x_range = diagram.GRID_x_max - diagram.GRID_x_min
        y_range = diagram.GRID_y_max - diagram.GRID_y_min
        cx_world = diagram.GRID_x_min + ((lx + lw / 2 - gx) / max(gw, 0.0001)) * x_range
        cy_world = diagram.GRID_y_min + ((ly + lh / 2 - gy) / max(gh, 0.0001)) * y_range
        vb.text(text, cx_world, cy_world,
                EXPORT_MOTOR_LABEL_FONT_SIZE, EXPORT_MOTOR_LABEL_COLOR)

    conn = diagram.connection
    if conn.phase_endpoints:
        shift = getattr(conn, 'shift_y', 0.0)
        for lbl_txt, tid in (('R', conn.phase_endpoints.get('R')),
                             ('U', conn.phase_endpoints.get('U'))):
            if not tid:
                continue
            xw = yw = None
            for wp in conn.wire_points:
                if wp.wire_id == tid:
                    xw, yw = wp.x, wp.y
                    break
            if xw is None:
                for j in conn.junctions:
                    if j.junction_id == tid:
                        xw, yw = j.x, j.y
                        break
            if xw is not None:
                col = (0.0, 0.6, 0.0, 1) if lbl_txt == 'R' else (0.8, 0.0, 0.0, 1)
                vb.text(lbl_txt, xw + 0.5, yw + shift + 0.5, 40, col)
