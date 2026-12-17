import random
import pygame

WIDTH = 960
HEIGHT = 600
FPS = 60
BORDER = 20

PADDLE_W = 14
PADDLE_H = 100
PADDLE_SPEED = 8
BALL_RADIUS = 14
BALL_SPEED_X = 7
BALL_SPEED_Y = 4
BALL_SPEEDUP = 0.04
BALL_MAX_SPEEDUP = 1.6


WIN_SCORE = 11

EASY_SPEED = 5
EASY_ERROR = 130
MEDIUM_SPEED = 7
MEDIUM_ERROR = 0

TELEPORT_ERROR = 0
TELEPORT_FRAMES = 2

BUTTON_W = 520
BUTTON_H = 60
BUTTON_GAP = 14

BACKGROUND_IMAGE = "background.png"

LINE_COLOR = (95, 110, 125)
P1_COLOR = (217, 119, 87)
P2_COLOR = (20, 20, 20)
BALL_COLOR = (35, 35, 50)
TEXT_COLOR = (30, 30, 40)
GRAY = (120, 125, 140)


window = None
font = None
small_font = None
button_font = None
badge_font = None
header_font = None
title_font = None
background = None
beep_sound = None
cursor_x = 0
cursor_y = 0
game_over = False
key_down = False

game_state = "MENU"
menu_state = "MAIN"
game_mode = 2
human_side = "left"
bot_difficulty = 1
winner_text = ""
winner_color = TEXT_COLOR
human_lost = False
cooldown = 0

waiting_serve = True
ball_speed = 1.0
teleported = False
bot_aim = None

score1 = 0
score2 = 0

player1 = {"x": 40, "y": 0, "up": pygame.K_w, "down": pygame.K_s, "color": P1_COLOR}
player2 = {"x": WIDTH - 40 - PADDLE_W, "y": 0, "up": pygame.K_UP, "down": pygame.K_DOWN, "color": P2_COLOR}
ball = {"x": 0, "y": 0, "dx": -BALL_SPEED_X, "dy": -BALL_SPEED_Y}


def clear_screen():
    window.blit(background, (0, 0))


def goto_xy(x, y):
    global cursor_x, cursor_y
    cursor_x = x
    cursor_y = y


def mvprintw(y, x, text, color):
    goto_xy(x, y)
    window.blit(font.render(text, True, color), (cursor_x, cursor_y))


def menu_print(y, text, color=TEXT_COLOR, f=None):
    if f is None:
        f = small_font
    text_surf = f.render(text, True, color)
    x = WIDTH // 2 - text_surf.get_width() // 2
    window.blit(text_surf, (x, y))


def refresh_screen():
    pygame.display.flip()


def getch_input():
    global key_down
    key_down = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return None
        if event.type == pygame.KEYDOWN:
            key_down = True
    return pygame.key.get_pressed()


def get_screen_size():
    return HEIGHT, WIDTH


def hide_cursor(hide):
    pygame.mouse.set_visible(not hide)


def beep():
    if beep_sound is not None:
        beep_sound.play()


def flush_input():
    pygame.event.clear()



def paddle_draw(p):
    pygame.draw.rect(window, p["color"], (p["x"], p["y"], PADDLE_W, PADDLE_H), border_radius=7)


def paddle_move(p, keys):
    speed = PADDLE_SPEED * ball_speed
    if keys[p["up"]] and p["y"] > BORDER:
        p["y"] = max(p["y"] - speed, BORDER)
    if keys[p["down"]] and p["y"] < HEIGHT - BORDER - PADDLE_H:
        p["y"] = min(p["y"] + speed, HEIGHT - BORDER - PADDLE_H)


def paddle_get_x(p):
    return p["x"]


def paddle_get_y(p):
    return p["y"]


def ball_draw():
    pygame.draw.circle(window, BALL_COLOR, (int(ball["x"]), int(ball["y"])), BALL_RADIUS)


def ball_update():
    ball["x"] = ball["x"] + ball["dx"]
    ball["y"] = ball["y"] + ball["dy"]


def ball_handle_wall_collision():
    if ball["y"] <= BORDER + BALL_RADIUS or ball["y"] >= HEIGHT - BORDER - BALL_RADIUS:
        ball["dy"] = -ball["dy"]


def ball_handle_paddle_collision(p, side):
    x = paddle_get_x(p)
    y = paddle_get_y(p)
    near_x = x - BALL_RADIUS <= ball["x"] <= x + PADDLE_W + BALL_RADIUS
    near_y = y <= ball["y"] <= y + PADDLE_H
    if near_x and near_y and ball["dx"] * side < 0:
        speed_up()
        ball["dx"] = side * BALL_SPEED_X * ball_speed
        beep()
        return True
    return False


def speed_up():
    global ball_speed
    ball_speed = min(ball_speed + BALL_SPEEDUP, BALL_MAX_SPEEDUP)
    if ball["dy"] > 0:
        ball["dy"] = BALL_SPEED_Y * ball_speed
    else:
        ball["dy"] = -BALL_SPEED_Y * ball_speed


def ball_check_scoring():
    global score1, score2, ball_speed
    scored = False

    if ball["x"] < 0:
        score2 += 1
        scored = True
        direction = -1
    elif ball["x"] > WIDTH:
        score1 += 1
        scored = True
        direction = 1

    if scored:
        ball_speed = 1.0
        ball_reset()
        ball["dx"] = direction * BALL_SPEED_X
        reset_paddles()
        check_win_condition()
    return scored


def ball_reset():
    global teleported, bot_aim
    teleported = False
    bot_aim = None
    ball["x"] = WIDTH // 2
    ball["y"] = HEIGHT // 2
    if ball["dy"] > 0:
        ball["dy"] = BALL_SPEED_Y * ball_speed
    else:
        ball["dy"] = -BALL_SPEED_Y * ball_speed


def get_bot_difficulty_name():
    if human_side == "left":
        names = ["GPT 5", "GPT 6.2 Sol", "GPT 6.3 Astra"]
    else:
        names = ["Sonnet 5.5", "Opus 5.5", "Fable 5.2"]
    return names[bot_difficulty - 1]


def get_bot_paddle():
    return player2 if human_side == "left" else player1


def get_bot_side():
    return "right" if human_side == "left" else "left"


def predict_ball_y(target_x):
    x = ball["x"]
    y = ball["y"]
    dx = ball["dx"]
    dy = ball["dy"]
    while (dx > 0 and x < target_x) or (dx < 0 and x > target_x):
        x = x + dx
        y = y + dy
        if y <= BORDER + BALL_RADIUS or y >= HEIGHT - BORDER - BALL_RADIUS:
            dy = -dy
    return y


def bot_teleport(bot, side):
    global teleported

    coming = (side == "right" and ball["dx"] > 0) or (side == "left" and ball["dx"] < 0)
    if not coming:
        teleported = False
        return

    if teleported:
        return

    if side == "right":
        target_x = bot["x"] - BALL_RADIUS
    else:
        target_x = bot["x"] + PADDLE_W + BALL_RADIUS

    if abs(target_x - ball["x"]) > abs(ball["dx"]) * TELEPORT_FRAMES:
        return

    new_y = predict_ball_y(target_x) - PADDLE_H // 2
    new_y = new_y + random.randint(-TELEPORT_ERROR, TELEPORT_ERROR)
    new_y = max(BORDER, min(new_y, HEIGHT - BORDER - PADDLE_H))

    bot["y"] = new_y
    teleported = True


def bot_move():
    global bot_aim
    bot = get_bot_paddle()
    side = get_bot_side()

    if bot_difficulty == 3:
        bot_teleport(bot, side)
        return
    elif bot_difficulty == 1:
        speed = EASY_SPEED * ball_speed
        error = EASY_ERROR
    else:
        speed = MEDIUM_SPEED * ball_speed
        error = MEDIUM_ERROR

    coming = (side == "right" and ball["dx"] > 0) or (side == "left" and ball["dx"] < 0)
    if coming:
        if bot_aim is None:
            if side == "right":
                target_x = bot["x"] - BALL_RADIUS
            else:
                target_x = bot["x"] + PADDLE_W + BALL_RADIUS
            bot_aim = predict_ball_y(target_x) + random.randint(-error, error)
        target_y = bot_aim - PADDLE_H // 2
    else:
        bot_aim = None
        target_y = HEIGHT // 2 - PADDLE_H // 2

    if bot["y"] < target_y - speed:
        bot["y"] = min(bot["y"] + speed, HEIGHT - BORDER - PADDLE_H)
    elif bot["y"] > target_y + speed:
        bot["y"] = max(bot["y"] - speed, BORDER)


def get_buttons():
    if game_state == "GAME_OVER":
        return [
            {"key": pygame.K_RETURN, "label": "Enter", "text": "Играть снова", "color": winner_color},
            {"key": pygame.K_ESCAPE, "label": "Esc", "text": "В главное меню", "color": GRAY},
            {"key": pygame.K_q, "label": "Q", "text": "Выход", "color": GRAY},
        ]
    if menu_state == "MAIN":
        return [
            {"key": pygame.K_1, "label": "1", "text": "Игра с ботом", "color": P1_COLOR},
            {"key": pygame.K_2, "label": "2", "text": "Игра на двоих", "color": P2_COLOR},
            {"key": pygame.K_q, "label": "Q", "text": "Выход", "color": GRAY},
        ]
    if menu_state == "TEAM":
        return [
            {"key": pygame.K_1, "label": "1", "text": "Anthropic", "color": P1_COLOR},
            {"key": pygame.K_2, "label": "2", "text": "GPT", "color": P2_COLOR},
            {"key": pygame.K_ESCAPE, "label": "Esc", "text": "Назад", "color": GRAY},
        ]

    if human_side == "left":
        names = ["GPT 5", "GPT 6.2 Sol", "GPT 6.3 Astra"]
        color = P2_COLOR
    else:
        names = ["Sonnet 5.5", "Opus 5.5", "Fable 5.2"]
        color = P1_COLOR
    return [
        {"key": pygame.K_1, "label": "1", "text": names[0], "color": color},
        {"key": pygame.K_2, "label": "2", "text": names[1], "color": color},
        {"key": pygame.K_3, "label": "3", "text": names[2], "color": color},
        {"key": pygame.K_ESCAPE, "label": "Esc", "text": "Назад", "color": GRAY},
    ]


def button_rect(i):
    if game_state == "GAME_OVER":
        top = 330
    elif menu_state == "DIFFICULTY":
        top = 200
    else:
        top = 260
    x = WIDTH // 2 - BUTTON_W // 2
    y = top + i * (BUTTON_H + BUTTON_GAP)
    return pygame.Rect(x, y, BUTTON_W, BUTTON_H)


def draw_button(i, button):
    rect = button_rect(i)
    color = button["color"]

    pygame.draw.rect(window, (255, 255, 255), rect, border_radius=16)
    pygame.draw.rect(window, color, rect, 2, border_radius=16)

    badge = pygame.Rect(rect.x + 10, rect.y + 10, 70, rect.h - 20)
    pygame.draw.rect(window, color, badge, border_radius=10)
    label = badge_font.render(button["label"], True, (255, 255, 255))
    window.blit(label, (badge.centerx - label.get_width() // 2, badge.centery - label.get_height() // 2))

    text = button_font.render(button["text"], True, TEXT_COLOR)
    window.blit(text, (badge.right + 20, rect.centery - text.get_height() // 2))


def draw_buttons():
    buttons = get_buttons()
    for i in range(len(buttons)):
        draw_button(i, buttons[i])


def get_choice(keys):
    if cooldown > 0:
        return None
    for button in get_buttons():
        if keys[button["key"]]:
            return button["key"]
    return None



def init_game():
    global window, font, small_font, button_font, badge_font, header_font, title_font, background
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    window = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Two-Player Paddle Game")
    font = pygame.font.SysFont("arial", 72, bold=True)
    small_font = pygame.font.SysFont("arial", 32, bold=True)
    button_font = pygame.font.SysFont("arial", 28, bold=True)
    badge_font = pygame.font.SysFont("arial", 22, bold=True)
    header_font = pygame.font.SysFont("arial", 50, bold=True)
    title_font = pygame.font.SysFont("arial", 96, bold=True)
    hide_cursor(True)

    background = pygame.image.load(BACKGROUND_IMAGE).convert()

    height, width = get_screen_size()
    player1["y"] = height // 2 - PADDLE_H // 2
    player2["y"] = height // 2 - PADDLE_H // 2
    ball_reset()


def end_game():
    pygame.quit()


def reset_paddles():
    player1["y"] = HEIGHT // 2 - PADDLE_H // 2
    player2["y"] = HEIGHT // 2 - PADDLE_H // 2


def reset_game():
    global score1, score2, waiting_serve, ball_speed
    score1 = 0
    score2 = 0
    waiting_serve = True
    ball_speed = 1.0
    ball_reset()
    ball["dx"] = -BALL_SPEED_X
    reset_paddles()


def check_win_condition():
    global game_state, winner_text, winner_color, human_lost
    left_won = score1 >= WIN_SCORE and score1 - score2 >= 2
    right_won = score2 >= WIN_SCORE and score2 - score1 >= 2
    if not left_won and not right_won:
        return

    game_state = "GAME_OVER"
    if left_won:
        winner_color = P1_COLOR
        bot_won = game_mode == 1 and human_side == "right"
        player_name = "Anthropic"
    else:
        winner_color = P2_COLOR
        bot_won = game_mode == 1 and human_side == "left"
        player_name = "GPT"

    human_lost = bot_won


def draw():
    clear_screen()
    if game_state == "MENU":
        draw_menu()
    elif game_state == "PLAYING":
        draw_borders()
        paddle_draw(player1)
        paddle_draw(player2)
        ball_draw()
        draw_scores()
    elif game_state == "GAME_OVER":
        draw_borders()
        draw_game_over()
    refresh_screen()


def draw_overlay(alpha):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((255, 255, 255, alpha))
    window.blit(overlay, (0, 0))


def draw_menu():
    draw_overlay(170)
    if menu_state == "MAIN":
        menu_print(60, "PONG", TEXT_COLOR, title_font)
        menu_print(175, "Anthropic  vs  GPT", GRAY)

    elif menu_state == "TEAM":
        menu_print(130, "Выберите команду", TEXT_COLOR, header_font)

    elif menu_state == "DIFFICULTY":
        if human_side == "left":
            menu_print(50, "Вы играете за Anthropic", P1_COLOR)
        else:
            menu_print(50, "Вы играете за GPT", P2_COLOR)
        menu_print(105, "Выберите соперника", TEXT_COLOR, header_font)
    draw_buttons()


def draw_game_over():
    draw_overlay(200)

    if game_mode == 2:
        if winner_color == P1_COLOR:
            menu_print(55, "ПОБЕДИЛ ANTHROPIC!", winner_color, font)
        else:
            menu_print(55, "ПОБЕДИЛ GPT!", winner_color, font)
    elif human_lost:
        menu_print(40, "ВЫ ЗАБАНЕНЫ!", (200, 0, 0), title_font)
    else:
        menu_print(40, "МЯСНОЙ ПРОКСИ", winner_color, header_font)
        menu_print(100, "ПОБЕДИЛ!", winner_color, header_font)

    menu_print(170, winner_text, winner_color)

    score_text = str(score1) + " : " + str(score2)
    menu_print(220, score_text, TEXT_COLOR, font)

    draw_buttons()


def draw_borders():
    pygame.draw.rect(window, LINE_COLOR, (BORDER, BORDER, WIDTH - 2 * BORDER, HEIGHT - 2 * BORDER), 3, border_radius=18)
    for y in range(BORDER + 10, HEIGHT - BORDER - 10, 34):
        pygame.draw.rect(window, LINE_COLOR, (WIDTH // 2 - 2, y, 4, 18))
    pygame.draw.circle(window, LINE_COLOR, (WIDTH // 2, HEIGHT // 2), 70, 3)


def draw_scores():
    mvprintw(35, WIDTH // 2 - 100, str(score1), P1_COLOR)
    mvprintw(35, WIDTH // 2 + 60, str(score2), P2_COLOR)


def handle_menu_input(choice):
    global game_state, game_mode, bot_difficulty, menu_state, human_side, cooldown

    if choice is None:
        return
    cooldown = 15

    if menu_state == "MAIN":
        if choice == pygame.K_1:
            menu_state = "TEAM"
        elif choice == pygame.K_2:
            game_mode = 2
            game_state = "PLAYING"
            reset_game()

    elif menu_state == "TEAM":
        if choice == pygame.K_1:
            human_side = "left"
            game_mode = 1
            menu_state = "DIFFICULTY"
        elif choice == pygame.K_2:
            human_side = "right"
            game_mode = 1
            menu_state = "DIFFICULTY"
        elif choice == pygame.K_ESCAPE:
            menu_state = "MAIN"

    elif menu_state == "DIFFICULTY":
        if choice == pygame.K_1 or choice == pygame.K_2 or choice == pygame.K_3:
            bot_difficulty = choice - pygame.K_0     # K_1 -> 1, K_2 -> 2, K_3 -> 3
            game_state = "PLAYING"
            reset_game()
        elif choice == pygame.K_ESCAPE:
            menu_state = "TEAM"


def input_keys():
    global game_over, game_state, menu_state, cooldown, waiting_serve

    keys = getch_input()
    if keys is None or keys[pygame.K_q]:
        game_over = True
        return

    if game_state == "MENU":
        choice = get_choice(keys)
        if choice == pygame.K_q:
            game_over = True
            return
        handle_menu_input(choice)

    elif game_state == "PLAYING":
        if keys[pygame.K_ESCAPE]:
            game_state = "MENU"
            menu_state = "MAIN"
            cooldown = 15
            return

        if waiting_serve and cooldown == 0 and key_down:
            waiting_serve = False

        if waiting_serve:
            return

        if game_mode == 2:
            paddle_move(player1, keys)
            paddle_move(player2, keys)
        else:
            if human_side == "left":
                paddle_move(player1, keys)
            else:
                paddle_move(player2, keys)
            bot_move()

    elif game_state == "GAME_OVER":
        choice = get_choice(keys)
        if choice == pygame.K_RETURN:
            game_state = "PLAYING"
            reset_game()
            cooldown = 15
        elif choice == pygame.K_ESCAPE:
            game_state = "MENU"
            menu_state = "MAIN"
            cooldown = 15
        elif choice == pygame.K_q:
            game_over = True


def logic():
    if game_state != "PLAYING" or waiting_serve:
        return

    ball_update()
    ball_handle_wall_collision()
    ball_handle_paddle_collision(player1, 1)
    ball_handle_paddle_collision(player2, -1)
    ball_check_scoring()


def run():
    global cooldown
    clock = pygame.time.Clock()
    flush_input()

    while not game_over:
        draw()
        input_keys()
        logic()

        if cooldown > 0:
            cooldown -= 1

        clock.tick(FPS)


init_game()
run()
end_game()
