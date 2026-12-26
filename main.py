"""
Math Game - verze pro pygame, kterou jde spustit i v prohlížeči (pygbag).

Spuštění na počítači:     python main.py
Spuštění v prohlížeči:    python -m pygbag .   (pak otevři http://localhost:8000)
"""
import asyncio
import json
import os
import sys
from random import randrange, choice

import pygame

from math_engine import get_result
from game_objects import Text_to_print, Bucket, Rectangle, set_y_offset

width = 900
height = 650
TOUCH_BREAKPOINT = 760
TOUCH_LANDSCAPE_PANEL_RATIO = 0.23
TOUCH_LANDSCAPE_PANEL_MIN = 210
TOUCH_LANDSCAPE_PANEL_MAX = 360
TOUCH_MENU_PANEL_RATIO = 0.38
TOUCH_MENU_PANEL_MIN = 300
TOUCH_MENU_PANEL_MAX = 420
TOUCH_PORTRAIT_PANEL_RATIO = 0.42
TOUCH_PORTRAIT_PANEL_MIN = 280
TOUCH_PORTRAIT_PANEL_MAX = 460
BASE_SPEED = 100
TOUCH_SPEED_MULTIPLIER = 1.25


def detect_touch_controls():
    if not IN_BROWSER:
        return False
    import platform
    window = platform.window
    navigator = getattr(window, "navigator", None)
    touch_points = int(getattr(navigator, "maxTouchPoints", 0) or 0)
    viewport_width = int(getattr(window, "innerWidth", width) or width)
    return touch_points > 0 or viewport_width < TOUCH_BREAKPOINT


def is_portrait_layout():
    return height > width


def touch_panel_rect():
    if is_portrait_layout():
        panel_height = min(
            height,
            max(TOUCH_PORTRAIT_PANEL_MIN,
                min(TOUCH_PORTRAIT_PANEL_MAX,
                    round(height * TOUCH_PORTRAIT_PANEL_RATIO))))
        return pygame.Rect(
            0, height - panel_height, width, panel_height)
    if main:
        panel_width = min(
            width,
            max(TOUCH_MENU_PANEL_MIN,
                min(TOUCH_MENU_PANEL_MAX,
                    round(width * TOUCH_MENU_PANEL_RATIO))))
        return pygame.Rect(width - panel_width, 0, panel_width, height)
    panel_width = min(
        width,
        max(TOUCH_LANDSCAPE_PANEL_MIN,
            min(TOUCH_LANDSCAPE_PANEL_MAX,
                round(width * TOUCH_LANDSCAPE_PANEL_RATIO))))
    return pygame.Rect(
        width - panel_width, 0, panel_width, height)


def touch_font_size(size):
    scale = max(1.15, min(1.5, min(width / 900, height / 650)))
    return max(1, round(size * scale))


def touch_mode_rect():
    panel = touch_panel_rect()
    top = panel.bottom - (48 if is_portrait_layout() else 50)
    return pygame.Rect(panel.left + 14, top, panel.width - 28, 40)


def touch_controls_toggle_rect():
    button_width = min(280, max(200, round(width * 0.16)))
    button_width = min(button_width, width - 16)
    return pygame.Rect(width - button_width - 8, 18, button_width, 44)


def responsive_font_example():
    scale = max(game_area_width() / 900, game_area_height() / 650, 1.0)
    if touch_controls:
        scale = max(scale, 1.15)
    return round(17 * min(1.5, scale))


def refresh_game_metrics():
    global font_example, headline_y
    font_example = responsive_font_example()
    headline_y = game_area_height() - 2 * font_example
    y_offset = touch_panel_rect().height if touch_controls and is_portrait_layout() else 0
    set_y_offset(y_offset)
    for text_object in objects:
        text_object.font_size = font_example
        text_object.max_width = bucket_text_max_width()


def starting_speed():
    return round(BASE_SPEED * (TOUCH_SPEED_MULTIPLIER if touch_controls else 1))


def touch_panel_center_x():
    panel = touch_panel_rect()
    return panel.centerx


def touch_panel_top():
    panel = touch_panel_rect()
    return panel.top


def game_area_width():
    if touch_controls and not is_portrait_layout():
        return max(200, touch_panel_rect().left)
    return width


def game_area_height():
    if touch_controls and is_portrait_layout():
        return max(200, touch_panel_rect().top)
    return height


def bucket_text_max_width():
    bucket_width = (game_area_width() - distance_of_buckets) / 5
    return max(1, round(bucket_width - distance_of_buckets -
                        2 * space_of_lines - 8))


def rectangle_text_max_width(rectangle):
    return max(1, round(rectangle.coordx[2] - rectangle.coordx[0] - 8))


def draw_touch_button(rect, label, font_size=22):
    radius = max(6, round(6 * touch_font_size(1)))
    pygame.draw.rect(screen, (55, 55, 65), rect, border_radius=radius)
    pygame.draw.rect(screen, (190, 190, 200), rect, max(2, round(2 * touch_font_size(1))),
                     border_radius=radius)
    font = pygame.font.Font(None, touch_font_size(font_size))
    text = font.render(label, True, colors[0][:3])
    screen.blit(text, text.get_rect(center=rect.center))


def touch_letter_rects():
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    panel = touch_panel_rect()
    columns = 7 if is_portrait_layout() else 6
    gap = 4
    margin = 12
    button_width = (panel.width - 2 * margin - (columns - 1) * gap) // columns
    button_height = 40 if is_portrait_layout() else 36
    start_x = panel.left + margin
    start_y = panel.top + round(panel.height * 0.22)
    rects = []
    for index, letter in enumerate(letters):
        column = index % columns
        row = index // columns
        rect = pygame.Rect(
            start_x + column * (button_width + gap),
            start_y + row * (button_height + gap),
            button_width, button_height)
        rects.append((rect, letter))
    return rects


def touch_name_action_rects():
    panel = touch_panel_rect()
    margin = 8 if is_portrait_layout() else 12
    gap = 4
    button_height = 40 if is_portrait_layout() else 38
    row_bottom_gap = 96 if is_portrait_layout() else 94
    button_width = (panel.width - 2 * margin - 2 * gap) // 3
    top = panel.bottom - row_bottom_gap
    return [
        pygame.Rect(panel.left + margin + index * (button_width + gap),
                    top, button_width, button_height)
        for index in range(3)
    ]


def touch_difficulty_rects():
    panel = touch_panel_rect()
    button_size = 52
    gap = 8
    start_x = panel.centerx - (3 * button_size + 2 * gap) // 2
    top = panel.top + round(panel.height * 0.25)
    return [
        pygame.Rect(start_x + index * (button_size + gap), top,
                    button_size, button_size)
        for index in range(3)
    ]


def touch_menu_action_rects():
    panel = touch_panel_rect()
    left = panel.left + 14
    button_width = panel.width - 28
    return (
        pygame.Rect(left, panel.top + round(panel.height * 0.45),
                    button_width, 40),
        pygame.Rect(left, panel.top + round(panel.height * 0.60),
                    button_width, 52),
    )


def touch_game_over_rects():
    panel = touch_panel_rect()
    button_width = panel.width - 28
    left = panel.left + 14
    return (
        pygame.Rect(left, panel.top + round(panel.height * 0.32),
                    button_width, 52),
        pygame.Rect(left, panel.top + round(panel.height * 0.52),
                    button_width, 52),
    )


def draw_touch_controls():
    panel = touch_panel_rect()
    pygame.draw.rect(screen, (24, 24, 32), panel)
    if is_portrait_layout():
        pygame.draw.line(screen, (100, 100, 115),
                         (panel.left, panel.top), (panel.right, panel.top), 2)
    else:
        pygame.draw.line(screen, (100, 100, 115),
                         (panel.left, panel.top), (panel.left, panel.bottom), 2)

    if main:
        title = pygame.font.Font(None, touch_font_size(26)).render(
            "PLAYER", True, colors[0][:3])
        title_y = panel.top + 20 if is_portrait_layout() else panel.top + 35
        screen.blit(title, title.get_rect(center=(panel.centerx, title_y)))
        player_text = pygame.font.Font(None, touch_font_size(24)).render(
            player_name() + ("_" if not name_done else ""),
            True, colors[0][:3])
        name_y = panel.top + 62 if is_portrait_layout() else panel.top + 60
        screen.blit(player_text, player_text.get_rect(center=(panel.centerx, name_y)))
        if not name_done:
            for rect, letter in touch_letter_rects():
                draw_touch_button(rect, letter, 20)
            for rect, label, font_size in zip(
                    touch_name_action_rects(), ("SPACE", "DELETE", "OK"), (17, 15, 19)):
                draw_touch_button(rect, label, font_size)
        else:
            for index, rect in enumerate(touch_difficulty_rects(), 1):
                draw_touch_button(rect, str(index))
            edit_rect, start_rect = touch_menu_action_rects()
            draw_touch_button(edit_rect, "EDIT NAME", 19)
            draw_touch_button(start_rect, "START", 24)
        draw_touch_button(touch_mode_rect(), "KEYBOARD MODE", 18)
        return

    if game_over:
        play_rect, menu_rect = touch_game_over_rects()
        draw_touch_button(play_rect, "PLAY AGAIN", 20)
        draw_touch_button(menu_rect, "MENU", 22)
        return

    title = pygame.font.Font(None, touch_font_size(26)).render(
        "ANSWER", True, colors[0][:3])
    screen.blit(title, title.get_rect(center=(panel.centerx,
                                               panel.top + round(panel.height * 0.08))))
    answer_text = pygame.font.Font(None, touch_font_size(34)).render(
        typed_answer() or " ", True, colors[0][:3])
    screen.blit(answer_text, answer_text.get_rect(center=(panel.centerx,
                                                           panel.top + round(panel.height * 0.19))))

    for rect, key in answer_key_rects():
        draw_touch_button(rect, key, max(22, round(rect.height * 0.48))
                          if key != "DEL" else max(17, round(rect.height * 0.36)))
    draw_touch_button(answer_enter_rect(), "ENTER", 22)


def answer_key_rects():
    keys = ("1", "2", "3", "4", "5", "6",
            "7", "8", "9", "-", "0", "DEL")
    panel = touch_panel_rect()
    columns = 4 if is_portrait_layout() else 3
    rows = (len(keys) + columns - 1) // columns
    margin = max(12, round(panel.width * 0.045))
    gap = max(6, round(panel.width * 0.02))
    key_top = panel.top + round(panel.height * (0.22 if is_portrait_layout() else 0.26))
    enter_height = max(44, round(panel.height * 0.13))
    enter_top = panel.bottom - margin - enter_height
    key_height = min(
        76,
        max(44, (enter_top - key_top - gap * (rows - 1) - gap) // rows))
    key_width = (panel.width - 2 * margin - gap * (columns - 1)) // columns
    rects = []
    for index, key in enumerate(keys):
        column = index % columns
        row = index // columns
        rect = pygame.Rect(panel.left + margin + column * (key_width + gap),
                           key_top + row * (key_height + gap),
                           key_width, key_height)
        rects.append((rect, key))
    return rects


def answer_enter_rect():
    panel = touch_panel_rect()
    margin = max(12, round(panel.width * 0.045))
    enter_height = max(44, round(panel.height * 0.13))
    return pygame.Rect(panel.left + margin, panel.bottom - margin - enter_height,
                       panel.width - 2 * margin, enter_height)


def set_touch_controls(enabled):
    global touch_controls
    if touch_controls == enabled:
        return
    old_area_width = game_area_width()
    old_area_height = game_area_height()
    touch_controls = enabled
    refresh_game_metrics()
    if main:
        for collection in (main_texts, main_questions, possibilities):
            collection.clear()
        main_screen()
    else:
        rebuild_for_orientation(old_area_width, old_area_height)


def handle_pointer_down(position, is_touch=False):
    global name_done, main, game_over

    if is_touch and not touch_controls and main:
        set_touch_controls(True)
        return

    if main:
        if touch_controls and touch_mode_rect().collidepoint(position):
            set_touch_controls(False)
            return
        if not touch_controls:
            if touch_controls_toggle_rect().collidepoint(position):
                set_touch_controls(True)
            return
        if not name_done:
            for rect, letter in touch_letter_rects():
                if rect.collidepoint(position) and len(name) < MAX_NAME_LENGTH:
                    name.append(letter)
                    return
            space_rect, delete_rect, ok_rect = touch_name_action_rects()
            if space_rect.collidepoint(position):
                if name and len(name) < MAX_NAME_LENGTH:
                    name.append(" ")
            elif delete_rect.collidepoint(position):
                if name:
                    name.pop()
            elif ok_rect.collidepoint(position) and name:
                name_done = True
            return

        for index, rect in enumerate(touch_difficulty_rects(), 1):
            if rect.collidepoint(position):
                difficulty[:] = [index]
                return
        edit_rect, start_rect = touch_menu_action_rects()
        if start_rect.collidepoint(position) and difficulty:
            main = False
            refresh_game_metrics()
            start_game()
            return
        if edit_rect.collidepoint(position):
            name_done = False
            difficulty.clear()
        return

    if game_over:
        play_rect, menu_rect = touch_game_over_rects()
        if play_rect.collidepoint(position):
            new_game()
            game_over = False
        elif menu_rect.collidepoint(position):
            old_area_width = game_area_width()
            old_area_height = game_area_height()
            game_over = False
            main = True
            difficulty.clear()
            refresh_game_metrics()
            rebuild_for_orientation(old_area_width, old_area_height)
        return

    panel = touch_panel_rect()
    for rect, key in answer_key_rects():
        if rect.collidepoint(position):
            if "ENTER" not in answer and not answer_correct:
                if key.isdigit():
                    answer.append(int(key))
                elif key == "-" and not answer:
                    answer.append("-")
                elif key == "DEL" and answer:
                    answer.pop()
            return
    if answer_enter_rect().collidepoint(position):
        if answer and "ENTER" not in answer and not answer_correct:
            answer.append("ENTER")


def browser_viewport_size():
    if sys.platform != "emscripten":
        return None
    try:
        import platform
        window = platform.window
        viewport_width = int(getattr(window, "innerWidth", width) or width)
        viewport_height = int(getattr(window, "innerHeight", height) or height)
        if viewport_width > 0 and viewport_height > 0:
            return viewport_width, viewport_height
    except Exception:
        pass
    return None


def configure_browser_canvas():
    import platform

    window = platform.window
    config = getattr(window, "config", None)
    if config is not None:
        # Let the viewport-aware display size replace pygbag's fixed-aspect sizing.
        config.user_canvas_managed = 1

    canvas = window.canvas
    canvas.style.position = "fixed"
    canvas.style.left = "0"
    canvas.style.top = "0"
    canvas.style.width = "100vw"
    canvas.style.height = "100vh"
    canvas.style.margin = "0"

    document = platform.document
    document.documentElement.style.width = "100%"
    document.documentElement.style.height = "100%"
    document.body.style.width = "100%"
    document.body.style.height = "100%"
    document.body.style.margin = "0"
    document.body.style.padding = "0"
    document.body.style.overflow = "hidden"


def resize_surface(new_width, new_height):
    global width, height, touch_controls, screen
    new_width = max(320, int(new_width))
    new_height = max(480, int(new_height))
    if new_width == width and new_height == height:
        return
    old_area_width = game_area_width()
    old_area_height = game_area_height()
    width, height = new_width, new_height
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    touch_controls = detect_touch_controls()
    refresh_game_metrics()
    rebuild_for_orientation(old_area_width, old_area_height)


def update_viewport_size():
    global width, height, touch_controls, screen
    new_size = browser_viewport_size()
    if new_size is None:
        return False
    new_width, new_height = new_size
    if new_width == width and new_height == height:
        return False
    old_area_width = game_area_width()
    old_area_height = game_area_height()
    width, height = new_width, new_height
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    touch_controls = detect_touch_controls()
    refresh_game_metrics()
    rebuild_for_orientation(old_area_width, old_area_height)
    return True


pygame.init()
initial_viewport = browser_viewport_size()
if initial_viewport is not None:
    width, height = initial_viewport
    configure_browser_canvas()
screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
pygame.display.set_caption("Math Game")

font_example = 17
speed = 100
headline_y = height - 2 * font_example
objects = []
right_examples = []
answer = []
right_answers = []
results = []
numbers = []
operation = []
operations = [" + ", " - ", " x ", " : "]
headlines = []
buckets = []
rectangles = []
score = [0]
colors = [(255, 255, 255, 250), (255, 255, 0, 255), (192, 192, 192, 255),
          (218, 165, 32, 255), (255, 0, 0, 255), (154, 205, 50, 255),
          (0, 255, 255, 250), (173, 255, 47, 255), (0, 255, 0, 255)]

distance_of_buckets = 10
space_of_lines = 3

answer_correct = False
# jak dlouho (v sekundách) zůstane vidět správná odpověď
CORRECT_ANSWER_TIME = 0.8
counter = 0

min_x = []
max_x = []
starter_position = [0, 0]
starter_speed = speed

possible_y_objects = []
possible_x_objects = []
used_x_objects = []
game_over = False
end_texts = []
main = True
main_texts = []
name = []
name_done = False
main_questions = []
possibilities = []
difficulty = []
running = True

MAX_NAME_LENGTH = 20
SCORES_FILE = "data_in_json.txt"     # na počítači
SCORES_KEY = "math_game_scores"      # v prohlížeči (localStorage)
IN_BROWSER = sys.platform == "emscripten"
touch_controls = detect_touch_controls()
refresh_game_metrics()
speed = starting_speed()
starter_speed = speed


class _SilentSound:
    """Náhrada zvuku, když zvuk nejde spustit (např. počítač bez zvukovky)"""
    def play(self):
        pass


def load_sound(file_name):
    try:
        return pygame.mixer.Sound(file_name)
    except pygame.error:
        return _SilentSound()


right_sound = load_sound("beep.ogg")
wrong_sound = load_sound("oops.ogg")


def main_screen():
    """
    Generates texts for the main screen and adds them to the list
    """
    headline = Text_to_print(2 * font_example,
                             [width / 2, headline_y - 3 * font_example],
                             0, "M A T H  G A M E", colors[3])
    instruction = Text_to_print(font_example,
                                [width / 2, 2 * font_example],
                                0, "Press SPACE BAR to Play", colors[0])
    main_texts.extend([headline, instruction])
    generate_questions()
    generate_possibilities()


def generate_questions():
    """
    Generates questions for the main screen and adds them to the list
    """
    questions_x = min(300, width * 0.42)
    instruction1 = Text_to_print(font_example,
                                 [questions_x, 2 * height / 3],
                                 0, "Your name:", colors[0])
    instruction2 = Text_to_print(font_example,
                                 [questions_x, 2 * height / 3 - 2 * font_example],
                                 0, "Choose difficulty:", colors[0])
    choice_text = Text_to_print(font_example,
                                [questions_x, 2 * height / 3 - 8 * font_example],
                                0, "Your choice:", colors[0])
    main_questions.extend([instruction1, instruction2, choice_text])


def generate_possibilities():
    """
    Generates possibilities for main screen and adds them to the list
    """
    texts = ["addition, substraction", "multiply, division", "mix"]
    description_x = min(350, width * 0.44)
    number_x = min(620, width * 0.78)
    for i, text in enumerate(texts):
        y = 2 * height / 3 - 2 * (i + 1) * font_example
        description = Text_to_print(font_example, [description_x, y], 0, text, colors[0])
        number = Text_to_print(font_example, [number_x, y], 0, str(i + 1), colors[0])
        possibilities.extend([description, number])


def player_name():
    """Returns the name entered by the user as a string"""
    return "".join(name)


def generate_headlines():
    """
    Generates headlines for game and adds them to the list
    """
    x = (buckets[3].coordx[0] - buckets[1].coordx[0]) / 2 + buckets[1].coordx[0]
    headline1 = Text_to_print(
        font_example, [x, headline_y], 0, "ANSWER", colors[0],
        max_width=rectangle_text_max_width(rectangles[0]))
    headline2 = Text_to_print(
        font_example, [game_area_width() - x, headline_y], 0, "SCORE", colors[0],
        max_width=rectangle_text_max_width(rectangles[1]))
    headline3 = Text_to_print(font_example,
                              [width / 2, headline_y - 3 * font_example],
                              0, "M A T H  G A M E", colors[3])
    headlines.extend([headline1, headline2, headline3])


def generate_buckets():
    """Generates 5 buckets"""
    x1 = distance_of_buckets
    area_width = game_area_width()
    x3 = (area_width - distance_of_buckets) / 5
    side = x3 - x1
    y1 = (font_example + 2) * 3 + 2 * space_of_lines + 3
    y2 = space_of_lines

    k1 = x1 + space_of_lines
    l2 = y2 + space_of_lines
    k3 = x3 - space_of_lines

    bucket1 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y1], colors[0], 1.5)
    buckets.append(bucket1)
    possible_x_objects.append((k1 + k3) / 2)

    bucket1_1 = Bucket([k1, k1, k3, k3], [y1, l2, l2, y1], colors[0], 1.5)
    buckets.append(bucket1_1)

    for i in range(4):
        x1 += distance_of_buckets + side
        k1 = x1 + space_of_lines
        x3 += distance_of_buckets + side
        k3 = x3 - space_of_lines
        bucket = Bucket([x1, x1, x3, x3], [y1, y2, y2, y1], colors[0], 1.5)
        buckets.append(bucket)
        bucket0_1 = Bucket([k1, k1, k3, k3], [y1, l2, l2, y1], colors[0], 1.5)
        buckets.append(bucket0_1)
        possible_x_objects.append((k1 + k3) / 2)

    for j in range(3):
        possible_y_objects.append(l2 + space_of_lines)
        l2 += font_example


def generate_rectangle_answer():
    """Generates rectangle - space for answer"""
    x1 = buckets[1].coordx[0]   # x2
    x3 = buckets[3].coordx[0]   # x4
    y2 = headline_y - font_example  # y3
    y1 = y2 - 3 * font_example    # y4
    rect_answer = Rectangle([x1, x1, x3, x3], [y1, y2, y2, y1], colors[0], 1.5)
    rectangles.append(rect_answer)


def generate_rectangle_score():
    """Generates rectangle - space for score"""
    x1 = buckets[-4].coordx[2]
    x3 = buckets[-2].coordx[2]
    y2 = headline_y - font_example  # y3
    y1 = y2 - 3 * font_example    # y4
    rect_score = Rectangle([x1, x1, x3, x3], [y1, y2, y2, y1], colors[0], 1.5)
    rectangles.append(rect_score)


def generate_div_line():
    """Generates dividing line"""
    indentation = 3
    x1 = indentation
    x3 = game_area_width() - indentation
    y2 = rectangles[0].coordy[0] - font_example
    y1 = y2 - font_example
    div_line1 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y1], colors[1], 1.5)
    k1 = x1 + space_of_lines
    k3 = x3 - space_of_lines
    l2 = y2 - space_of_lines
    div_line2 = Bucket([k1, k1, k3, k3], [y1, l2, l2, y1], colors[1], 1.5)
    buckets.extend([div_line1, div_line2])


def starter_coord():
    """Generates initial coordinates for starter"""
    area_width = game_area_width()
    distance = (area_width - distance_of_buckets) / 5 - 2 * distance_of_buckets
    starter_position[0] = distance / 2 + 2.5 * distance_of_buckets
    starter_position[1] = buckets[11].coordy[0]
    min_x.append(starter_position[0])
    max_x.append(area_width - starter_position[0])


def update_starter():
    """
    Creates objects acoording to current coordinates and adds them to the list
    """
    # buckets 12-15
    distance = (game_area_width() - distance_of_buckets) / 5 - 2 * distance_of_buckets
    x3 = starter_position[0] - distance / 2  # x4
    x1 = x3 - distance_of_buckets  # x2
    y2 = starter_position[1]  # y3
    y1 = y2 + font_example - space_of_lines
    y4 = y2 - font_example - space_of_lines
    starter1 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y4], colors[1], 1.5)
    x1 -= space_of_lines
    x3 -= space_of_lines
    y2 -= space_of_lines
    starter1_1 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y4], colors[1], 1.5)
    x3 = starter_position[0] + distance / 2
    x1 = x3 + distance_of_buckets
    y2 = starter_position[1]
    y1 = y2 + font_example - space_of_lines
    y4 = y2 - font_example - space_of_lines
    starter2 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y4], colors[1], 1.5)
    x1 += space_of_lines
    x3 += space_of_lines
    y2 -= space_of_lines
    starter2_2 = Bucket([x1, x1, x3, x3], [y1, y2, y2, y4], colors[1], 1.5)
    buckets.extend([starter1, starter1_1, starter2, starter2_2])


def find_y_coord(number):
    """
    Finds y coordinate for object with example. There can be a maximum of 3
    objects on one x coordinate
    """
    if number < 3:
        objects[-1].coord[1] = possible_y_objects[number]


def check_answer(number1, number2, answer, operation):
    """Checks if the answer is right"""
    result = get_result(number1, number2, operation)
    for_check = string_to_int(answer)
    return for_check == result


def string_to_int(answer):
    """
    Input is a list answer. Function returns it as a number or None if the
    list is empty
    """
    string = "".join(str(item) for item in answer if item != "ENTER")
    try:
        return int(string)
    except ValueError:
        return None


def typed_answer():
    """Returns what the user has typed so far (to show it on the screen)"""
    return "".join(str(item) for item in answer if item != "ENTER")


def number_generator():
    """Adds two random numbers to the list"""
    number1 = randrange(0, 11)
    number2 = randrange(0, 11)
    numbers.extend([number1, number2])


def choose_operation(level):
    """Function chooses math operation acoording to the difficulty and adds
    it to the list"""
    if level == 1:
        operation.append(choice(operations[:2]))
    elif level == 2:
        operation.append(choice(operations[2:]))
    else:
        operation.append(choice(operations))


def take_closest(num, collection):
    """
    From possible x coordinates returns the number which is closest to the x
    coordinate of the starter
    """
    return min(collection, key=lambda x: abs(x - num))


def generate_object():
    """Generates new object with example and adds it to the list"""
    x = take_closest(starter_position[0], possible_x_objects)
    y = buckets[-1].coordy[3] - font_example
    number_generator()
    choose_operation(difficulty[-1])
    color = choice(colors[1:])
    if numbers[0] == 0 and operation[-1] == " : ":
        # aby nedošlo k dělení nulou
        if difficulty[-1] == 2:
            operation.append(operations[2])
        else:
            choose_operation(1)
    if operation[-1] == " : ":
        result = numbers[0] * numbers[1]
        example = str(result) + operation[-1] + str(numbers[0]) + " = "
    else:
        example = str(numbers[0]) + operation[-1] + str(numbers[1]) + " = "
    text = Text_to_print(font_example, [x, y], speed, example, color,
                         max_width=bucket_text_max_width())
    objects.append(text)


def update_score():
    """Function for drawing the current score state"""
    x = (buckets[3].coordx[0] - buckets[1].coordx[0]) / 2 + buckets[1].coordx[0]
    y = headline_y - 3 * font_example
    if right_examples:
        color = right_examples[-1].color
    else:
        color = colors[0]
    points = Text_to_print(
        font_example, [game_area_width() - x, y], 0, str(score[0]), color,
        max_width=rectangle_text_max_width(rectangles[1]))
    points.draw_text("center")


def update_answer():
    """Functions for drawing the right answer"""
    x = (buckets[3].coordx[0] - buckets[1].coordx[0]) / 2 + buckets[1].coordx[0]
    y = headline_y - 3 * font_example
    if right_examples:
        color = right_examples[-1].color
    else:
        color = colors[0]
    answer_text = Text_to_print(
        font_example, [x, y], 0, str(results[-1]), color,
        max_width=rectangle_text_max_width(rectangles[0]))
    answer_text.draw_text("center")


def screen_game_over():
    """
    Generates text objects for game over screen, adds them to the list and
    calls the function that saves the score
    """
    math_game = "M A T H  G A M E"
    headline = Text_to_print(
                2 * font_example,
                [width / 2, 2 * height / 3],
                0, math_game, colors[3])
    text = "YOUR SCORE WAS " + str(score[0])
    text_end = Text_to_print(
                font_example, [width / 2, height / 2], 0, text, colors[0])
    text1 = "Do you want to play again  (Y/N)?"
    decision = Text_to_print(
                font_example,
                [width / 2, 50],
                0, text1, colors[0])
    end_texts.extend([text_end, decision, headline])
    json_processing()


# --- ukládání skóre --------------------------------------------------------
# V prohlížeči se skóre ukládá do localStorage (každý hráč vidí jen to své,
# uložené ve svém prohlížeči). Na počítači do souboru jako dřív.

def load_scores():
    """Returns saved scores as a dictionary, or None if nothing is saved yet"""
    try:
        if IN_BROWSER:
            import platform
            raw = platform.window.localStorage.getItem(SCORES_KEY)
        elif os.path.exists(SCORES_FILE):
            with open(SCORES_FILE, encoding="utf-8") as file:
                raw = file.read()
        else:
            raw = None
        if not raw:
            return None
        return {key: int(value) for key, value in json.loads(raw).items()}
    except Exception:
        # poškozená nebo nedostupná data - začneme znovu
        return None


def save_scores(data):
    """Saves scores (dictionary name -> score)"""
    raw = json.dumps(data, ensure_ascii=False, indent=2)
    try:
        if IN_BROWSER:
            import platform
            platform.window.localStorage.setItem(SCORES_KEY, raw)
        else:
            with open(SCORES_FILE, "w", encoding="utf-8") as file:
                file.write(raw)
    except Exception:
        pass   # když se uložit nepovede, hra jede dál


def json_processing():
    """
    Loads saved scores. If nothing is saved yet, saves the first result and
    evaluates it. Otherwise checks the max score and saves the results.
    """
    data = load_scores()
    if data is not None:
        check_max_score(data)
        save_scores(data)
    else:
        save_scores({player_name(): score[0]})

        if score[0] > 500:
            evaluation_good = Text_to_print(
                              font_example,
                              [width / 2, height / 2 - 2 * font_example],
                              0, "Good job", colors[0])
            end_texts.append(evaluation_good)
        else:
            evaluation_bad = Text_to_print(
                             font_example,
                             [width / 2, height / 2 - 2 * font_example],
                             0, "I think you can do better", colors[0])
            end_texts.append(evaluation_bad)


def is_same_key(data):
    """Returns whether the player has already played this game"""
    return player_name() in data


def check_max_score(data):
    """
    Checks and evaluates score. Creates objects with results and adds them to
    the list
    """
    if is_same_key(data):
        if better_than_before(data):
            max_key = max(data, key=data.get)
            if player_name() == max_key:
                congrats1 = Text_to_print(
                            font_example,
                            [width / 2, height / 2 - 4 * font_example],
                            0, "Wow! Now you have the best score of all!",
                            colors[4])
                end_texts.append(congrats1)
            else:
                almost = Text_to_print(
                            font_example,
                            [width / 2, height / 2 - 4 * font_example],
                            0, "Great job! But... " + max_key +
                            " is still better with score " +
                            str(data[max_key]), colors[0])
                end_texts.append(almost)

    else:
        data[player_name()] = score[0]
        max_key = max(data, key=data.get)
        if player_name() == max_key:
            congrats1 = Text_to_print(
                        font_example,
                        [width / 2, height / 2 - 4 * font_example],
                        0, "Wow! Now you have the best score of all!",
                        colors[4])
            end_texts.append(congrats1)
        else:
            not_great = Text_to_print(
                        font_example,
                        [width / 2, height / 2 - 4 * font_example],
                        0, max_key + " is still better with score " +
                        str(data[max_key]), colors[0])
            end_texts.append(not_great)


def better_than_before(data):
    """
    Evaluates whether the player has a better result than before. If user is
    better than before new result will be saved. Creates object with result
    and adds it to the list
    """
    if data[player_name()] < score[0]:
        congrats = Text_to_print(
                   font_example,
                   [width / 2, height / 2 - 2 * font_example],
                   0, "Super! You did better than before!", colors[0])
        end_texts.append(congrats)
        data[player_name()] = score[0]
        return True
    else:
        loser = Text_to_print(
                font_example,
                [width / 2, height / 2 - 2 * font_example],
                0, "Oh no! You were worse than before!", colors[0])
        end_texts.append(loser)
        return False


def new_game():
    """Function for preparing a new game"""
    global speed, starter_speed, answer_correct, counter

    reset()
    objects.clear()
    end_texts.clear()
    used_x_objects.clear()
    right_examples.clear()
    speed = starting_speed()
    starter_speed = speed
    score[0] = 0
    results.clear()
    answer_correct = False
    counter = 0
    generate_object()


def reset():
    """Clears lists for answer, numbers, right answers and operation"""
    answer.clear()
    numbers.clear()
    right_answers.clear()
    operation.clear()


def start_game():
    """Calls functions to start the game"""
    # při návratu z menu se herní plocha generuje znovu, proto ji nejdřív smažeme
    for collection in (buckets, rectangles, headlines, possible_x_objects,
                       possible_y_objects, min_x, max_x):
        collection.clear()
    generate_buckets()
    generate_rectangle_answer()
    generate_rectangle_score()
    generate_headlines()
    generate_div_line()
    starter_coord()
    update_starter()
    new_game()


def on_draw():
    """
    Function for drawing all objects. They are divided according to in which
    part of the game they should be drawn
    """
    screen.fill((0, 0, 0))

    if main:
        if touch_controls:
            if main_texts:
                main_texts[0].draw_text("center")
        else:
            for text in main_texts:
                text.draw_text("center")
            for question in main_questions:
                question.draw_text("right")
            for possibility in possibilities:
                possibility.draw_text("left")
            cursor = "_" if not name_done and pygame.time.get_ticks() % 1000 < 500 else ""
            name_x = min(350, width * 0.44)
            name_text = Text_to_print(font_example, [name_x, 2 * height / 3], 0,
                                      player_name() + cursor, colors[0])
            name_text.draw_text("left")
            if name_done and not difficulty:
                hint = Text_to_print(font_example,
                                     [name_x, 2 * height / 3 - 8 * font_example],
                                     0, "press 1, 2 or 3", colors[2])
                hint.draw_text("left")
            if difficulty:
                chosen = Text_to_print(font_example,
                                       [name_x, 2 * height / 3 - 8 * font_example],
                                       0, str(difficulty[-1]), colors[0])
                chosen.draw_text("left")

    elif game_over:
        if touch_controls:
            area_width = game_area_width()
            area_height = game_area_height()
            Text_to_print(2 * font_example,
                          [area_width / 2, area_height * 0.7], 0,
                          "M A T H  G A M E", colors[3]).draw_text("center")
            Text_to_print(font_example,
                          [area_width / 2, area_height * 0.5], 0,
                          "YOUR SCORE WAS " + str(score[0]), colors[0]).draw_text("center")
        else:
            for text in end_texts:
                text.draw_text("center")

    else:
        for i in range(len(objects)):
            # u padajícího příkladu ukážeme, co uživatel zatím napsal
            if i == len(objects) - 1 and objects[i].speed > 0 and not answer_correct:
                objects[i].draw_text("left", typed_answer())
            else:
                objects[i].draw_text("left")

        del buckets[12:16]
        update_starter()
        for j in range(len(headlines)):
            headlines[j].draw_text("center")

        for k in range(len(buckets)):
            buckets[k].draw_bucket()

        for l in range(len(rectangles)):
            rectangles[l].draw_rectangle()

        update_score()

        if results:
            update_answer()

    if touch_controls:
        draw_touch_controls()
    elif main:
        draw_touch_button(touch_controls_toggle_rect(), "TOUCH CONTROLS", 19)


# --- klávesnice --------------------------------------------------------------

KEYPAD_DIGITS = {
    pygame.K_KP0: 0, pygame.K_KP1: 1, pygame.K_KP2: 2, pygame.K_KP3: 3,
    pygame.K_KP4: 4, pygame.K_KP5: 5, pygame.K_KP6: 6, pygame.K_KP7: 7,
    pygame.K_KP8: 8, pygame.K_KP9: 9,
}


def digit_from_key(event):
    """
    Returns the digit for the pressed key, or None. Works with the numeric
    keypad and also with the number row - even on the Czech keyboard, where
    the number row types ě, š, č...
    """
    if pygame.K_0 <= event.key <= pygame.K_9:
        return event.key - pygame.K_0
    if event.key in KEYPAD_DIGITS:
        return KEYPAD_DIGITS[event.key]
    scancode = getattr(event, "scancode", 0)
    if 30 <= scancode <= 39:      # fyzické klávesy 1-9 a 0 v horní řadě
        return (scancode - 29) % 10
    return None


def is_minus(event):
    return event.key in (pygame.K_MINUS, pygame.K_KP_MINUS) or event.unicode == "-"


def is_enter(event):
    return event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)


def on_key_press(event):
    """
    Main screen - the user types a name (backspace deletes the last
    character), confirms it with enter, chooses difficulty 1-3 and starts
    the game with space bar.
    Game running - digits (number row or num pad), minus, backspace, enter.
    Game over - Y for new game, N for return to the main screen
    """
    global game_over, main, name_done

    if main:
        if not name_done:
            if event.key == pygame.K_BACKSPACE:
                if name:
                    name.pop()
            elif is_enter(event):
                if name:
                    name_done = True
            elif event.unicode and event.unicode.isprintable() \
                    and len(name) < MAX_NAME_LENGTH:
                if name or event.unicode != " ":   # jméno nezačíná mezerou
                    name.append(event.unicode)
        else:
            digit = digit_from_key(event)
            if digit in (1, 2, 3):
                difficulty.append(digit)
            elif event.key == pygame.K_BACKSPACE:
                # návrat k úpravě jména
                name_done = False
                difficulty.clear()
            elif event.key == pygame.K_SPACE and difficulty:
                main = False
                start_game()
        return

    if game_over:
        if event.key == pygame.K_y:
            new_game()
            game_over = False
        elif event.key == pygame.K_n:
            # v prohlížeči nejde zavřít okno, vrátíme se do menu
            game_over = False
            main = True
            difficulty.clear()
        return

    if "ENTER" not in answer and not answer_correct:
        digit = digit_from_key(event)
        if digit is not None:
            answer.append(digit)
        elif is_minus(event):
            answer.append("-")
        elif event.key == pygame.K_BACKSPACE:
            if answer:
                answer.pop()
        elif is_enter(event) and answer:
            answer.append("ENTER")


def update(dt):
    """
    Function for game update
    Starter moves to the left and to the right. It has set the max x coord
    User answer correct - the counter is substracted to keep the result
    displayed for a while
    No answer - the example falls down acoording to possible y coord
    Enter in answer - evaluates if answer is correct. If yes - score  and speed
    are increased, if no - score and speed are decreased. Sound is played.
    Function checks whether the game is not over
    After evaluation generates new object
    """
    global answer_correct
    global counter
    global game_over
    global speed
    global starter_speed

    starter_position[0] += starter_speed * dt
    if starter_position[0] > max_x[0]:
        starter_position[0] = max_x[0]
        starter_speed = - abs(speed)
    if starter_position[0] < min_x[0]:
        starter_position[0] = min_x[0]
        starter_speed = abs(speed)

    if answer_correct is True:
        counter -= dt
        if counter <= 0:
            answer_correct = False
            reset()
            del objects[-1]
            generate_object()

    else:
        objects[-1].coord[-1] -= objects[-1].speed * dt
        if objects[-1].coord[1] < possible_y_objects[-1] + font_example:
            find_y_coord(used_x_objects.count(objects[-1].coord[0]))
            if used_x_objects.count(objects[-1].coord[0]) == 3:
                game_over = True
                screen_game_over()
            used_x_objects.append(objects[-1].coord[0])
            objects[-1].speed = 0

        if "ENTER" in answer:
            if check_answer(numbers[0], numbers[1], answer, operation):
                results.append(get_result(numbers[0], numbers[1], operation))
                right_examples.append(objects[-1])
                objects[-1].speed = 0
                if answer_correct is False:
                    counter = CORRECT_ANSWER_TIME
                answer_correct = True
                right_sound.play()
                int_answer = string_to_int(answer)
                objects[-1].text = "-* " + str(int_answer) + " *-"
                if operation[-1] in operations[:2]:
                    score[0] += 5
                else:
                    score[0] += 10
                if speed < 200:
                    speed += 2
            else:
                find_y_coord(used_x_objects.count(objects[-1].coord[0]))
                objects[-1].speed = 0
                if used_x_objects.count(objects[-1].coord[0]) == 3:
                    game_over = True
                    screen_game_over()
                used_x_objects.append(objects[-1].coord[0])
                wrong_sound.play()
                if score[0] > 0:
                    score[0] -= 1
                speed -= 1
            answer.clear()

    # pokud poslední objekt ze seznamu dopadl, vytvoř nový
    if not game_over and not answer_correct and \
            objects[-1].coord[1] in possible_y_objects and objects[-1].speed == 0:
        result = get_result(numbers[0], numbers[1], operation)
        objects[-1].text = objects[-1].text + str(result)
        results.append(objects[-1].text)
        reset()
        generate_object()


def tick(dt):
    """
    Calls function update after the start of the game
    """
    if not main and not game_over:
        update(dt)


def rebuild_for_orientation(old_area_width, old_area_height):
    """Rebuild fixed-position UI and game geometry after rotation or resize."""
    for text in (main_texts, main_questions, possibilities, end_texts,
                 buckets, rectangles, headlines, possible_x_objects,
                 possible_y_objects, min_x, max_x):
        text.clear()

    if main:
        main_screen()
        return

    if not game_over:
        old_starter_x = starter_position[0]
        generate_buckets()
        generate_rectangle_answer()
        generate_rectangle_score()
        generate_headlines()
        generate_div_line()
        starter_coord()
        update_starter()

        if old_area_width > 0 and old_area_height > 0:
            scale_x = game_area_width() / old_area_width
            scale_y = game_area_height() / old_area_height
            for text_object in objects:
                text_object.coord[0] *= scale_x
                text_object.coord[1] *= scale_y
            starter_position[0] = old_starter_x * scale_x


async def main_loop():
    """
    Hlavní smyčka hry. Musí být async a v každém kroku zavolat
    asyncio.sleep(0), aby hra běžela i v prohlížeči.
    """
    global running
    clock = pygame.time.Clock()
    main_screen()

    while running:
        # Omezíme skok po přepnutí záložky, ale zachováme rychlost při nižším FPS.
        dt = min(clock.tick(60) / 1000, 0.25)
        update_viewport_size()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                resize_surface(event.w, event.h)
            elif event.type == pygame.KEYDOWN:
                on_key_press(event)
            elif event.type == pygame.FINGERDOWN:
                handle_pointer_down(
                    (int(event.x * screen.get_width()),
                     int(event.y * screen.get_height())), is_touch=True)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 \
                    and not getattr(event, "touch", False):
                handle_pointer_down(event.pos)
        tick(dt)
        on_draw()
        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


asyncio.run(main_loop())
