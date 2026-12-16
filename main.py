import pygame
import random
import math
import colorsys
import array
import json
import os

# ===================== ЗВУК =====================
pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512)
pygame.init()

def _make_sound(wave_func, duration=0.1, volume=0.35):
    sr = 22050
    n = int(sr * duration)
    buf = array.array('h')
    for i in range(n):
        t = i / sr
        v = max(-1.0, min(1.0, wave_func(t) * volume))
        buf.append(int(v * 32767))
    return pygame.mixer.Sound(buffer=buf)

sound_bounce = _make_sound(lambda t: math.sin(2*math.pi*520*t)*math.exp(-t*25), 0.09, 0.4)
sound_wall   = _make_sound(lambda t: math.sin(2*math.pi*300*t)*math.exp(-t*20), 0.07, 0.25)
sound_goal   = _make_sound(lambda t: math.sin(2*math.pi*140*t)*math.exp(-t*6),  0.25, 0.35)

def _make_bg_music():
    sr = 22050
    dur = 2.0
    n = int(sr * dur)
    buf = array.array('h')
    for i in range(n):
        t = i / sr
        w = (math.sin(2*math.pi*110*t)*0.45 +
             math.sin(2*math.pi*165*t)*0.25 +
             math.sin(2*math.pi*220*t)*0.15)
        pulse = 0.7 + 0.3 * math.sin(2*math.pi*0.5*t)
        v = max(-1.0, min(1.0, w * pulse * 0.18))
        buf.append(int(v * 32767))
    s = pygame.mixer.Sound(buffer=buf)
    s.play(loops=-1)
    return s

bg_music = _make_bg_music()

# ===================== ЭКРАН =====================
WIDTH, HEIGHT = 1280, 720   # под Android (Redmi 13C landscape 16:9)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Проект Славис (ПМГ) БЕТА ТЕСТ часть 2")
clock = pygame.time.Clock()

font_title = pygame.font.SysFont("Arial", 42, bold=True)
font_big   = pygame.font.SysFont("Arial", 34, bold=True)
font_med   = pygame.font.SysFont("Arial", 26, bold=True)
font_small = pygame.font.SysFont("Arial", 19)
font_tiny  = pygame.font.SysFont("Arial", 16)

BLACK=(0,0,0); WHITE=(255,255,255); GRAY=(125,125,125)
CYAN=(0,255,255); GREEN_OK=(0,255,120); RED=(255,60,60)

# ===================== ДОСТИЖЕНИЯ =====================
ACH_FILE = "slv_achievements.json"
ach = {"easy30": False, "medium30": False, "gold": False, "rainbow": False, "top1": False}
try:
    if os.path.exists(ACH_FILE):
        with open(ACH_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            for k in ach:
                if k in loaded:
                    ach[k] = bool(loaded[k])
except Exception:
    pass

def save_ach():
    try:
        with open(ACH_FILE, "w", encoding="utf-8") as f:
            json.dump(ach, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# ===================== СКИНЫ =====================
# 0..4 обычные, 5 золотой (закрыт), 6 радужный (закрыт)
SKINS = [
    ("Неоново-оранжевый", (255, 150, 0)),
    ("Неоново-розовый",   (255, 0, 255)),
    ("Неоново-красный",   (255, 40, 60)),
    ("Неоново-синий",     (0, 120, 255)),
    ("Неоново-зелёный",   (0, 255, 90)),
    ("Легендарный золотой", (255, 215, 0)),
    ("Мифический радужный", (255, 255, 255)),
]

def is_skin_unlocked(idx):
    if idx < 5:
        return True
    if idx == 5:
        return ach["gold"]
    if idx == 6:
        return ach["rainbow"]
    return False

PADDLE_W=15; PADDLE_H=95; BASE_PADDLE_SPEED=6
BALL_R=10; BASE_BALL_SPEED=6.0
TARGET_MIN, TARGET_MAX = 1, 21

# (название, описание, скорость, ошибка, задержка, предсказание)
DIFFICULTIES = [
    ("Лёгкий",   "Бот двигается обычно", 3.5, 85, 14, False),
    ("Средний",  "Бот играет хорошо",     6.0, 45, 8,  False),
    ("Безумный", "Бот играет очень хорошо, но его можно победить", 8.0, 28, 5, True),
]

# ===================== ЦВЕТА-ЭФФЕКТЫ =====================
def lerp(c1, c2, u):
    return (int(c1[0]+(c2[0]-c1[0])*u),
            int(c1[1]+(c2[1]-c1[1])*u),
            int(c1[2]+(c2[2]-c1[2])*u))

def rainbow_color(t, offset=0.0):
    hue = (t + offset) % 1.0
    r,g,b = colorsys.hsv_to_rgb(hue,1.0,1.0)
    return (int(r*255), int(g*255), int(b*255))

def gold_shimmer(t, offset=0.0):
    hue = 0.105 + 0.035*math.sin(t*2.2 + offset)
    v = 0.82 + 0.18*math.sin(t*3.0 + offset)
    r,g,b = colorsys.hsv_to_rgb(hue, 1.0, v)
    return (int(r*255), int(g*255), int(b*255))

def yin_shimmer(t):
    u = (math.sin(t*2.0)+1)/2
    black=(20,20,20); gray=(150,150,150); white=(250,250,250)
    if u < 0.5:
        return lerp(black, gray, u*2)
    return lerp(gray, white, (u-0.5)*2)

def red_yin_shimmer(t):
    u = (math.sin(t*1.8)+1)/2
    darkred=(150,10,10); gray=(170,170,170); white=(250,250,250)
    if u < 0.5:
        return lerp(darkred, gray, u*2)
    return lerp(gray, white, (u-0.5)*2)

def violet_shimmer(t):
    u = (math.sin(t*2.2)+1)/2
    return lerp((120,0,210), (235,160,255), u)

def skin_color(idx, ticks):
    t = ticks*0.001
    if idx < 5:
        return SKINS[idx][1]
    if idx == 5:
        return gold_shimmer(t)
    return rainbow_color(t*0.6)

# ===================== ПЕРЕМЕННЫЕ =====================
state = "menu"
menu_index = 0
menu_selected = False
ach_btn_selected = False

mode = "2p"
target_score = 5
accel_choice = 0
accel_selected = False
accel_mode = False
bot_diff_index = 0
bot_diff_selected = False
exit_choice = 1
exit_selected = False

skin1_idx = 0
skin2_idx = 1
p1_choice = 0
p2_choice = 1
skin_error_timer = 0.0

p1_y=p2_y=0.0
p1_dir=p2_dir=1
p1_speed=p2_speed=BASE_PADDLE_SPEED
bot_speed=bot_err=bot_delay=0
bot_pred=False; bot_timer=0; bot_target=0
ball_x=ball_y=0.0; ball_vx=ball_vy=0.0; ball_speed=BASE_BALL_SPEED
score1=score2=0; serve_timer=0
trail=[]; match_time_ms=0; winner_text=""
paused = False

# Уведомления
notif_queue = []
notif_current = None
notif_phase = "in"
notif_timer = 0.0

def queue_notif(kind):
    notif_queue.append(kind)

def update_notif(dt_sec):
    global notif_current, notif_phase, notif_timer
    if notif_current is None and notif_queue:
        notif_current = notif_queue.pop(0)
        notif_phase = "in"
        notif_timer = 0.0
    if notif_current is None:
        return
    notif_timer += dt_sec
    if notif_phase == "in" and notif_timer >= 0.5:
        notif_phase = "hold"; notif_timer = 0.0
    elif notif_phase == "hold" and notif_timer >= 30.0:
        notif_phase = "out"; notif_timer = 0.0
    elif notif_phase == "out" and notif_timer >= 0.5:
        notif_current = None; notif_phase = "in"; notif_timer = 0.0

def reset_match():
    global p1_y,p2_y,p1_dir,p2_dir,p1_speed,p2_speed
    global bot_speed,bot_err,bot_delay,bot_pred,bot_timer,bot_target
    global ball_x,ball_y,ball_vx,ball_vy,ball_speed
    global score1,score2,serve_timer,trail,match_time_ms,winner_text
    p1_y = HEIGHT//2 - PADDLE_H//2
    p2_y = HEIGHT//2 - PADDLE_H//2
    p1_dir = 1
    p2_dir = -1
    p1_speed = BASE_PADDLE_SPEED
    p2_speed = BASE_PADDLE_SPEED
    if mode == "bot":
        _, _, bot_speed, bot_err, bot_delay, bot_pred = DIFFICULTIES[bot_diff_index]
    bot_timer = 0
    bot_target = HEIGHT//2
    ball_x = WIDTH//2; ball_y = HEIGHT//2
    ball_vx = 0.0; ball_vy = 0.0
    ball_speed = BASE_BALL_SPEED
    score1 = 0; score2 = 0
    serve_timer = 180
    trail = []
    match_time_ms = 0
    winner_text = ""

def check_bot_win_unlocks():
    """Вызывается при победе игрока над ботом."""
    global ach
    if mode != "bot":
        return
    changed = False
    if bot_diff_index == 0 and target_score == 30 and not ach["easy30"]:
        ach["easy30"] = True; changed = True
    if bot_diff_index == 1 and target_score == 30 and not ach["medium30"]:
        ach["medium30"] = True; changed = True
    if bot_diff_index == 2 and target_score == 15 and not ach["gold"]:
        ach["gold"] = True; changed = True
        queue_notif("gold")
    if ach["easy30"] and ach["medium30"] and not ach["rainbow"]:
        ach["rainbow"] = True; changed = True
        queue_notif("rainbow")
    if ach["gold"] and ach["rainbow"] and not ach["top1"]:
        ach["top1"] = True; changed = True
        queue_notif("top1")
    if changed:
        save_ach()

# ===================== ФОН ИГРЫ =====================
GRASS_H = 70
GRASS_TOP = HEIGHT - GRASS_H
SUN_X, SUN_Y = WIDTH - 170, 125
SUN_R = 42

def build_sky():
    surf = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(10 + ratio*45)
        g = int(18 + ratio*70)
        b = int(55 + ratio*95)
        pygame.draw.line(surf, (r,g,b), (0,y), (WIDTH,y))
    for y in range(GRASS_TOP, HEIGHT):
        ratio = (y - GRASS_TOP) / GRASS_H
        r = int(20 + ratio*15)
        g = int(85 + ratio*60)
        b = int(30 + ratio*15)
        pygame.draw.line(surf, (r,g,b), (0,y), (WIDTH,y))
    return surf

sky_surf = build_sky()
rays_surf = pygame.Surface((440, 440), pygame.SRCALPHA)
overlay_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
overlay_surf.fill((0,0,0,80))

def draw_sky_and_sun(ticks):
    screen.blit(sky_surf, (0,0))
    t = ticks * 0.001
    rays_surf.fill((0,0,0,0))
    cx = cy = 220
    n_rays = 14
    for i in range(n_rays):
        ang = t*0.35 + i*(2*math.pi/n_rays)
        length = 78 + 26*math.sin(t*1.8 + i*1.1)
        for k in range(4):
            r1 = SUN_R + length*(k/4)
            r2 = SUN_R + length*((k+1)/4)
            alpha = int(115*(1 - k/4))
            x1 = cx + math.cos(ang)*r1
            y1 = cy + math.sin(ang)*r1
            x2 = cx + math.cos(ang)*r2
            y2 = cy + math.sin(ang)*r2
            pygame.draw.line(rays_surf, (255,235,120,alpha),
                             (int(x1),int(y1)), (int(x2),int(y2)), 3)
    screen.blit(rays_surf, (SUN_X-cx, SUN_Y-cy))
    pygame.draw.circle(screen, (255,205,70), (SUN_X,SUN_Y), SUN_R)
    pygame.draw.circle(screen, (255,240,150), (SUN_X,SUN_Y), int(SUN_R*0.72))
    for i in range(72):
        bx = int(i*(WIDTH/72))
        h = 12 + 8*abs(math.sin(i*1.7))
        sway = math.sin(t*2.2 + i*0.55)*5
        col = (30+(i%5)*8, 135+(i%4)*14, 45+(i%3)*10)
        pygame.draw.line(screen, col, (bx, GRASS_TOP+3),
                         (int(bx+sway), int(GRASS_TOP-h)), 2)
    screen.blit(overlay_surf, (0,0))

# ===================== ОБЛАКА (ЭКРАН ДОСТИЖЕНИЙ) =====================
def make_cloud_surface(scale=1.0):
    w = int(180*scale); h = int(90*scale)
    s = pygame.Surface((w,h), pygame.SRCALPHA)
    def ell(x,y,ww,hh):
        pygame.draw.ellipse(s, (255,255,255,140), (int(x*scale),int(y*scale),int(ww*scale),int(hh*scale)))
    ell(20,50,80,36)
    ell(60,30,70,44)
    ell(100,45,64,34)
    ell(50,55,90,30)
    return s

clouds = []
for _ in range(6):
    sc = random.uniform(0.7, 1.4)
    surf = make_cloud_surface(sc)
    x = random.randint(-200, WIDTH)
    y = random.randint(35, 300)
    sp = random.choice([-18, -12, 12, 18]) * random.uniform(0.7,1.2)
    clouds.append([x, y, sp, surf])

def update_and_draw_clouds(dt_sec):
    for c in clouds:
        c[0] += c[2]*dt_sec
        if c[0] > WIDTH+220:
            c[0] = -240
        elif c[0] < -260:
            c[0] = WIDTH+200
        screen.blit(c[3], (int(c[0]), int(c[1])))

# ===================== КОРОНА (ЭКРАН ДОСТИЖЕНИЙ) =====================
crown_surf = pygame.Surface((640, 400), pygame.SRCALPHA)
CROWN_CX, CROWN_CY, CROWN_S = 320, 360, 1.25

def crown_pts(poly, cx, cy, s):
    return [(cx + x*s, cy - y*s) for (x,y) in poly]

POLY_LEFT   = [(-180,0),(-60,0),(-60,110),(-90,110),(-140,190),(-180,70)]
POLY_CENTER = [(-60,0),(60,0),(60,110),(0,230),(-60,110)]
POLY_RIGHT  = [(60,0),(180,0),(180,70),(140,190),(90,110),(60,110)]

def draw_crown_big(ticks):
    t = ticks*0.001
    crown_surf.fill((0,0,0,0))
    gray = (150,150,150,110)
    if ach["rainbow"]:
        cL = (*rainbow_color(t*0.5), 235)
    else:
        cL = gray
    if ach["top1"]:
        cC = (*red_yin_shimmer(t), 235)
    else:
        cC = gray
    if ach["gold"]:
        cR = (*gold_shimmer(t), 235)
    else:
        cR = gray
    pygame.draw.polygon(crown_surf, cL, crown_pts(POLY_LEFT, CROWN_CX, CROWN_CY, CROWN_S))
    pygame.draw.polygon(crown_surf, cR, crown_pts(POLY_RIGHT, CROWN_CX, CROWN_CY, CROWN_S))
    pygame.draw.polygon(crown_surf, cC, crown_pts(POLY_CENTER, CROWN_CX, CROWN_CY, CROWN_S))
    crack_col = (55,55,55,210)
    if not ach["rainbow"]:
        pts = crown_pts([(-130,25),(-110,60),(-135,95),(-115,130)], CROWN_CX, CROWN_CY, CROWN_S)
        pygame.draw.lines(crown_surf, crack_col, False, pts, 3)
    if not ach["gold"]:
        pts = crown_pts([(130,25),(110,60),(135,95),(115,130)], CROWN_CX, CROWN_CY, CROWN_S)
        pygame.draw.lines(crown_surf, crack_col, False, pts, 3)
    if not ach["top1"]:
        pts = crown_pts([(-5,30),(10,80),(-12,120),(8,170)], CROWN_CX, CROWN_CY, CROWN_S)
        pygame.draw.lines(crown_surf, crack_col, False, pts, 3)
    screen.blit(crown_surf, (WIDTH//2 - 320, 70))

# ===================== ХЕЛПЕРЫ РИСОВАНИЯ =====================
BACK_RECT = pygame.Rect(10,10,48,48)

def draw_back_x():
    pygame.draw.line(screen, WHITE, (BACK_RECT.x+12, BACK_RECT.y+12),
                     (BACK_RECT.right-12, BACK_RECT.bottom-12), 4)
    pygame.draw.line(screen, WHITE, (BACK_RECT.right-12, BACK_RECT.y+12),
                     (BACK_RECT.x+12, BACK_RECT.bottom-12), 4)

def blit_center(surf, cx, y):
    screen.blit(surf, (cx - surf.get_width()//2, y))

def draw_rainbow_title(text, cx, y, font, ticks):
    t = ticks*0.001
    widths = [font.size(ch)[0] for ch in text]
    total = sum(widths)
    x = cx - total//2
    for i, ch in enumerate(text):
        if ch != " ":
            col = rainbow_color(t*0.35, i*0.05)
            glyph = font.render(ch, True, col)
            screen.blit(glyph, (x, y))
        x += widths[i]

def draw_alpha_rect(rect, color, radius=14):
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(s, color, s.get_rect(), border_radius=radius)
    screen.blit(s, rect.topleft)

def draw_btn(rect, text, font, bg=(220,220,220), fg=(20,20,20), alpha=235, radius=14):
    draw_alpha_rect(rect, (*bg, alpha), radius)
    t = font.render(text, True, fg)
    screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))

def draw_tri_btn(rect, direction):
    draw_alpha_rect(rect, (255,255,255,70), radius=18)
    cx, cy = rect.center
    if direction == "left":
        pts = [(cx-16, cy), (cx+14, cy-22), (cx+14, cy+22)]
    elif direction == "right":
        pts = [(cx+16, cy), (cx-14, cy-22), (cx-14, cy+22)]
    elif direction == "up":
        pts = [(cx, cy-16), (cx-22, cy+14), (cx+22, cy+14)]
    else:
        pts = [(cx, cy+16), (cx-22, cy-14), (cx+22, cy-14)]
    pygame.draw.polygon(screen, (255,255,255), pts)

def draw_static_rainbow_border(rect, radius=18, width=5):
    c = [(255,60,60),(255,160,40),(255,240,60),(60,220,90),(60,200,255),(150,80,255)]
    pygame.draw.line(screen, c[0], (rect.left+radius, rect.top),
                     (rect.right-radius, rect.top), width)
    pygame.draw.line(screen, c[2], (rect.right, rect.top+radius),
                     (rect.right, rect.bottom-radius), width)
    pygame.draw.line(screen, c[3], (rect.left+radius, rect.bottom),
                     (rect.right-radius, rect.bottom), width)
    pygame.draw.line(screen, c[5], (rect.left, rect.top+radius),
                     (rect.left, rect.bottom-radius), width)
    # углы (дуги)
    pygame.draw.arc(screen, c[1], (rect.left, rect.top, radius*2, radius*2),
                    math.pi/2, math.pi, width)
    pygame.draw.arc(screen, c[4], (rect.right-radius*2, rect.top, radius*2, radius*2),
                    0, math.pi/2, width)
    pygame.draw.arc(screen, c[4], (rect.right-radius*2, rect.bottom-radius*2, radius*2, radius*2),
                    3*math.pi/2, 2*math.pi, width)
    pygame.draw.arc(screen, c[1], (rect.left, rect.bottom-radius*2, radius*2, radius*2),
                    math.pi, 3*math.pi/2, width)

def draw_aura(rect, rgb, layers=2, spread=10, alpha=45):
    w = rect.w + spread*2*layers
    h = rect.h + spread*2*layers
    s = pygame.Surface((w,h), pygame.SRCALPHA)
    for k in range(layers):
        a = int(alpha * (1 - k/(layers+1)))
        r = pygame.Rect(spread*(layers-k), spread*(layers-k),
                        rect.w + spread*2*k, rect.h + spread*2*k)
        pygame.draw.rect(s, (*rgb, a), r, border_radius=18)
    screen.blit(s, (rect.x - spread*layers, rect.y - spread*layers))

# ===================== ПРЯМОУГОЛЬНИКИ UI =====================
MENU_ITEM_RECTS = [pygame.Rect(WIDTH//2-260, 220+i*80-32, 520, 64) for i in range(4)]
ACH_BTN_RECT = pygame.Rect(WIDTH-140, HEIGHT-140, 110, 110)
POINTS_LEFT  = pygame.Rect(WIDTH//2-230, 220, 80, 80)
POINTS_RIGHT = pygame.Rect(WIDTH//2+150, 220, 80, 80)
CONFIRM_RECT = pygame.Rect(WIDTH//2-160, 410, 320, 64)
ACCEL_YES = pygame.Rect(WIDTH//2-250, 300, 200, 80)
ACCEL_NO  = pygame.Rect(WIDTH//2+50, 300, 200, 80)
BOTDIFF_RECTS = [pygame.Rect(WIDTH//2-260, 170+i*110, 520, 76) for i in range(3)]
SKIN_P1_LEFT  = pygame.Rect(70, 230, 76, 76)
SKIN_P1_RIGHT = pygame.Rect(354, 230, 76, 76)
SKIN_P2_LEFT  = pygame.Rect(WIDTH-430, 230, 76, 76)
SKIN_P2_RIGHT = pygame.Rect(WIDTH-146, 230, 76, 76)
SKIN_CONFIRM  = pygame.Rect(WIDTH//2-160, HEIGHT-95, 320, 64)
EXIT_YES = pygame.Rect(WIDTH//2-230, 340, 200, 80)
EXIT_NO  = pygame.Rect(WIDTH//2+30, 340, 200, 80)
WIN_MENU_BTN = pygame.Rect(WIDTH//2-150, 430, 300, 64)
PAUSE_BTNS = [pygame.Rect(WIDTH//2-190, 240+i*90, 380, 68) for i in range(3)]
PAUSE_RECT = pygame.Rect(10,10,54,54)

P1_UP = pygame.Rect(60, HEIGHT-190, 80, 80)
P1_DOWN = pygame.Rect(60, HEIGHT-100, 80, 80)
P2_UP = pygame.Rect(WIDTH-140, HEIGHT-190, 80, 80)
P2_DOWN = pygame.Rect(WIDTH-140, HEIGHT-100, 80, 80)

def draw_game_arrow(rect, direction):
    draw_alpha_rect(rect, (255,255,255,55), radius=16)
    cx, cy = rect.center
    if direction == "up":
        pts = [(cx, cy-18), (cx-22, cy+16), (cx+22, cy+16)]
    else:
        pts = [(cx, cy+18), (cx-22, cy-16), (cx+22, cy-16)]
    pygame.draw.polygon(screen, (255,255,255), pts)

# ===================== ДЕЙСТВИЯ МЕНЮ (функции) =====================
def menu_confirm():
    global state, bot_diff_index, bot_diff_selected, p1_choice, p2_choice
    global exit_choice, exit_selected, skin_error_timer
    if menu_index == 0:
        state = "target2p"
    elif menu_index == 1:
        bot_diff_index = 0
        bot_diff_selected = False
        state = "bot_diff"
    elif menu_index == 2:
        p1_choice = skin1_idx
        p2_choice = skin2_idx
        skin_error_timer = 0.0
        state = "skin_menu"
    else:
        exit_choice = 1
        exit_selected = False
        state = "exit_confirm"

def target_confirm():
    global state, accel_choice, accel_selected
    state = "accel"
    accel_choice = 0
    accel_selected = False

def accel_confirm():
    global mode, accel_mode, state
    accel_mode = (accel_choice == 0)
    mode = "2p"
    reset_match()
    state = "game"
    paused_global_set(False)

def paused_global_set(v):
    global paused
    paused = v

def bot_diff_confirm():
    global state
    state = "bot_target"

def bot_target_confirm():
    global mode, accel_mode, state
    mode = "bot"
    accel_mode = False
    reset_match()
    state = "game"
    paused_global_set(False)

def skin_confirm():
    global state, skin1_idx, skin2_idx, skin_error_timer
    if is_skin_unlocked(p1_choice) and is_skin_unlocked(p2_choice):
        skin1_idx = p1_choice
        skin2_idx = p2_choice
        state = "menu"
    else:
        skin_error_timer = 1.5

def exit_confirm_action():
    global running, state
    if exit_choice == 0:
        running = False
    else:
        state = "menu"

# ===================== ОТРИСОВКА ЭКРАНОВ =====================
def draw_menu(ticks):
    screen.fill(BLACK)
    status_txt = "статус: игра пройдена" if ach["top1"] else "статус: игра не пройдена"
    status_col = GREEN_OK if ach["top1"] else RED
    st = font_small.render(status_txt, True, status_col)
    blit_center(st, WIDTH//2, 14)
    draw_rainbow_title("Проект Славис (ПМГ) БЕТА ТЕСТ часть 2", WIDTH//2, 48, font_title, ticks)
    items = ["Режим 2 игроков", "Против бота", "Выбор скина", "Выйти из игры"]
    for i, it in enumerate(items):
        r = MENU_ITEM_RECTS[i]
        selected = (i == menu_index)
        if selected:
            col = rainbow_color(ticks*0.0004)
            surf = font_big.render(it, True, col)
        else:
            col = WHITE
            surf = font_big.render(it, True, WHITE)
        screen.blit(surf, (r.centerx - surf.get_width()//2, r.centery - surf.get_height()//2))
        if selected:
            pygame.draw.rect(screen, col, r.inflate(-20,-10), 3, border_radius=14)
    hint = font_tiny.render("Тапни по пункту — выбрать, тапни ещё раз — подтвердить", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-40)
    # кнопка достижений
    draw_ach_button(ticks)

def draw_ach_button(ticks):
    r = ACH_BTN_RECT
    lbl = font_tiny.render("Достижения Slv", True, WHITE)
    screen.blit(lbl, (r.centerx - lbl.get_width()//2, r.y - 22))
    draw_alpha_rect(r, (20,20,30,220), radius=14)
    if ach_btn_selected:
        draw_static_rainbow_border(r, radius=14, width=4)
    else:
        pygame.draw.rect(screen, (120,120,120), r, 3, border_radius=14)
    # корона жёлтая
    cx = r.centerx; cy = r.y + 38
    crown_pts_local = [(-22,0),(-22,10),(-16,22),(-8,10),(0,28),(8,10),(16,22),(22,10),(22,0)]
    pts = [(cx + x, cy - y) for (x,y) in crown_pts_local]
    pygame.draw.polygon(screen, (255,215,0), pts)
    # кулак с пальцем вверх
    skin = (235,190,150)
    palm = pygame.Rect(cx-24, r.y+58, 48, 34)
    pygame.draw.rect(screen, skin, palm, border_radius=10)
    thumb = pygame.Rect(cx-8, r.y+42, 16, 32)
    pygame.draw.rect(screen, skin, thumb, border_radius=8)
    for k in range(3):
        pygame.draw.line(screen, (200,150,120),
                         (palm.x+10+k*12, palm.y+6), (palm.x+10+k*12, palm.bottom-6), 2)

def draw_points_screen(ticks, title_text):
    screen.fill(BLACK)
    draw_back_x()
    draw_rainbow_title(title_text, WIDTH//2, 40, font_big, ticks)
    q = font_med.render("До скольких очков играем?", True, WHITE)
    blit_center(q, WIDTH//2, 160)
    num = font_title.render(str(target_score), True, CYAN)
    blit_center(num, WIDTH//2, 220)
    draw_tri_btn(POINTS_LEFT, "left")
    draw_tri_btn(POINTS_RIGHT, "right")
    draw_btn(CONFIRM_RECT, "Подтвердить", font_med)
    hint = font_tiny.render("Стрелки — изменить, Подтвердить — начать", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-40)

def draw_accel_screen(ticks):
    screen.fill(BLACK)
    draw_back_x()
    draw_rainbow_title("Играть с ускорением?", WIDTH//2, 80, font_big, ticks)
    for i, (rect, txt) in enumerate([(ACCEL_YES,"Да"), (ACCEL_NO,"Нет")]):
        selected = (accel_choice == i)
        draw_alpha_rect(rect, (40,40,55,220), radius=16)
        col = rainbow_color(ticks*0.0004) if selected else WHITE
        surf = font_big.render(txt, True, col)
        screen.blit(surf, (rect.centerx - surf.get_width()//2, rect.centery - surf.get_height()//2))
        if selected:
            pygame.draw.rect(screen, col, rect, 3, border_radius=16)
    hint = font_tiny.render("Тапни вариант — выбрать, ещё раз — подтвердить", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-40)

def draw_bot_diff_screen(ticks):
    screen.fill(BLACK)
    draw_back_x()
    draw_rainbow_title("Против бота — сложность", WIDTH//2, 40, font_big, ticks)
    for i, (name, desc, *_) in enumerate(DIFFICULTIES):
        r = BOTDIFF_RECTS[i]
        selected = (i == bot_diff_index)
        draw_alpha_rect(r, (35,35,50,220), radius=14)
        col = rainbow_color(ticks*0.0004) if selected else WHITE
        surf = font_big.render(name, True, col)
        screen.blit(surf, (r.centerx - surf.get_width()//2, r.centery - surf.get_height()//2))
        if selected:
            pygame.draw.rect(screen, col, r, 3, border_radius=14)
            d = font_small.render(desc, True, (210,210,210))
            blit_center(d, WIDTH//2, r.bottom + 8)
    hint = font_tiny.render("Тапни сложность — выбрать, ещё раз — подтвердить", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-40)

def draw_skin_preview(cx, cy, idx, ticks):
    t = ticks*0.001
    preview = pygame.Rect(cx-22, cy-105, 44, 210)
    unlocked = is_skin_unlocked(idx)
    if not unlocked:
        draw_alpha_rect(preview, (70,70,70,220), radius=20)
        pygame.draw.rect(screen, (150,50,50), preview, 2, border_radius=20)
        lock = font_small.render("ЗАКРЫТО", True, RED)
        blit_center(lock, cx, cy-10)
    else:
        col = skin_color(idx, ticks)
        if idx == 5:
            draw_aura(preview, gold_shimmer(t), layers=2, spread=10, alpha=60)
        elif idx == 6:
            draw_aura(preview, rainbow_color(t*0.5), layers=2, spread=10, alpha=55)
        draw_alpha_rect(preview, (*col, 245), radius=20)
        pygame.draw.rect(screen, WHITE, preview, 2, border_radius=20)

def draw_skin_menu(ticks):
    screen.fill(BLACK)
    draw_back_x()
    draw_rainbow_title("Выбор скина", WIDTH//2, 18, font_big, ticks)
    # статусы над радужным
    if p1_choice == 6 or p2_choice == 6:
        l1 = "Лёгкий бот 30 очков: " + ("побеждён" if ach["easy30"] else "не побеждён")
        c1 = GREEN_OK if ach["easy30"] else RED
        l2 = "Средний бот 30 очков: " + ("побеждён" if ach["medium30"] else "не побеждён")
        c2 = GREEN_OK if ach["medium30"] else RED
        s1 = font_tiny.render(l1, True, c1)
        s2 = font_tiny.render(l2, True, c2)
        blit_center(s1, WIDTH//2, 64)
        blit_center(s2, WIDTH//2, 84)
    elif p1_choice == 5 or p2_choice == 5:
        l = "Безумный бот 15 очков: " + ("побеждён" if ach["gold"] else "не побеждён")
        c = GREEN_OK if ach["gold"] else RED
        s = font_tiny.render(l, True, c)
        blit_center(s, WIDTH//2, 64)

    cx1 = 250
    cx2 = WIDTH - 250
    blit_center(font_med.render("Игрок 1", True, WHITE), cx1, 108)
    blit_center(font_med.render("Игрок 2", True, WHITE), cx2, 108)
    draw_skin_preview(cx1, 255, p1_choice, ticks)
    draw_skin_preview(cx2, 255, p2_choice, ticks)
    draw_tri_btn(SKIN_P1_LEFT, "left")
    draw_tri_btn(SKIN_P1_RIGHT, "right")
    draw_tri_btn(SKIN_P2_LEFT, "left")
    draw_tri_btn(SKIN_P2_RIGHT, "right")
    # имена скинов
    n1 = font_small.render(SKINS[p1_choice][0], True, WHITE)
    n2 = font_small.render(SKINS[p2_choice][0], True, WHITE)
    blit_center(n1, cx1, 372)
    blit_center(n2, cx2, 372)
    blit_center(font_tiny.render(f"Скин {p1_choice+1} из 7", True, GRAY), cx1, 398)
    blit_center(font_tiny.render(f"Скин {p2_choice+1} из 7", True, GRAY), cx2, 398)
    draw_btn(SKIN_CONFIRM, "Подтвердить", font_med)
    if skin_error_timer > 0:
        err = font_small.render("Один из скинов закрыт!", True, RED)
        blit_center(err, WIDTH//2, HEIGHT-125)
    hint = font_tiny.render("Стрелки у игроков — листать скины, Подтвердить — применить обоим", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-32)

def draw_exit_confirm(ticks):
    screen.fill(BLACK)
    draw_back_x()
    draw_rainbow_title("Выйти из игры?", WIDTH//2, 120, font_big, ticks)
    msg = font_med.render("Ты точно хочешь выйти с игры?", True, WHITE)
    blit_center(msg, WIDTH//2, 240)
    for i, (rect, txt) in enumerate([(EXIT_YES,"Да"), (EXIT_NO,"Нет")]):
        selected = (exit_choice == i)
        draw_alpha_rect(rect, (40,40,55,220), radius=16)
        col = rainbow_color(ticks*0.0004) if selected else WHITE
        surf = font_big.render(txt, True, col)
        screen.blit(surf, (rect.centerx - surf.get_width()//2, rect.centery - surf.get_height()//2))
        if selected:
            pygame.draw.rect(screen, col, rect, 3, border_radius=16)
    hint = font_tiny.render("Тапни вариант — выбрать, ещё раз — подтвердить", True, GRAY)
    blit_center(hint, WIDTH//2, HEIGHT-40)

def draw_achievements_screen(ticks, dt_sec):
    # фон: небо + облака + корона
    screen.blit(sky_surf, (0,0))
    update_and_draw_clouds(dt_sec)
    draw_crown_big(ticks)
    draw_back_x()
    title = font_small.render("Достижения Slv", True, WHITE)
    blit_center(title, WIDTH//2, 14)

    t = ticks*0.001
    cards_y = [235, 365, 495]
    frame_x = 380
    frame_w = 540
    frame_h = 100

    # ---- Топ 1 ----
    r1 = pygame.Rect(frame_x, cards_y[0], frame_w, frame_h)
    draw_aura(r1, yin_shimmer(t), layers=2, spread=10, alpha=45)
    draw_aura(r1, (140,10,10), layers=2, spread=10, alpha=30)
    draw_alpha_rect(r1, (15,15,25,190), radius=10)
    yin = yin_shimmer(t)
    pygame.draw.rect(screen, yin, r1, 4, border_radius=10)
    # шипы по углам
    def spike(x, y, dx, dy):
        pts = [(x, y), (x + dx*16, y + dy*4), (x + dx*4, y + dy*16)]
        pygame.draw.polygon(screen, yin, pts)
    spike(r1.left, r1.top, -1, -1)
    spike(r1.right, r1.top, 1, -1)
    spike(r1.left, r1.bottom, -1, 1)
    spike(r1.right, r1.bottom, 1, 1)
    # текст Топ 1
    top1_txt = font_med.render("Топ 1", True, yin)
    screen.blit(top1_txt, (frame_x - 25 - top1_txt.get_width(), r1.centery - top1_txt.get_height()//2))
    # маленькая корона внутри слева
    small_cx = frame_x + 82
    small_cy = frame_y_baseline = r1.y + 88
    s_small = 0.22
    cL = yin_shimmer(t)
    cR = red_yin_shimmer(t)
    pygame.draw.polygon(screen, cL, crown_pts(POLY_LEFT, small_cx, small_cy, s_small))
    pygame.draw.polygon(screen, cL, crown_pts(POLY_CENTER, small_cx, small_cy, s_small))
    pygame.draw.polygon(screen, cR, crown_pts(POLY_RIGHT, small_cx, small_cy, s_small))
    leg = font_med.render("Легенда Slv", True, yin)
    screen.blit(leg, (frame_x + 150, r1.centery - leg.get_height()//2))
    draw_status_square(pygame.Rect(r1.right + 25, r1.y + 25, 50, 50), ach["top1"])

    # ---- Топ 2 ----
    r2 = pygame.Rect(frame_x, cards_y[1], frame_w, frame_h)
    gcol = gold_shimmer(t)
    draw_aura(r2, gcol, layers=2, spread=10, alpha=55)
    draw_alpha_rect(r2, (25,20,10,190), radius=10)
    pygame.draw.rect(screen, gcol, r2, 4, border_radius=10)
    top2_txt = font_med.render("Топ 2", True, gcol)
    screen.blit(top2_txt, (frame_x - 25 - top2_txt.get_width(), r2.centery - top2_txt.get_height()//2))
    inner2 = font_small.render("Получен легендарный скин", True, gcol)
    screen.blit(inner2, (r2.centerx - inner2.get_width()//2, r2.y + 12))
    # золотая ракетка
    gp = pygame.Rect(r2.centerx - 9, r2.y + 46, 18, 46)
    draw_aura(gp, gcol, layers=1, spread=6, alpha=70)
    draw_alpha_rect(gp, (*gcol, 245), radius=8)
    pygame.draw.rect(screen, WHITE, gp, 1, border_radius=8)
    draw_status_square(pygame.Rect(r2.right + 25, r2.y + 25, 50, 50), ach["gold"])

    # ---- Топ 3 ----
    r3 = pygame.Rect(frame_x, cards_y[2], frame_w, frame_h)
    draw_alpha_rect(r3, (15,15,25,190), radius=10)
    draw_static_rainbow_border(r3, radius=10, width=4)
    # Топ 3 — радужный, но не переливается: каждая буква свой цвет
    txt3 = "Топ 3"
    widths = [font_med.size(ch)[0] for ch in txt3]
    total = sum(widths)
    x = frame_x - 25 - total
    for i, ch in enumerate(txt3):
        if ch != " ":
            col = rainbow_color(0, i*0.14)
            g = font_med.render(ch, True, col)
            screen.blit(g, (x, r3.centery - g.get_height()//2))
        x += widths[i]
    vcol = violet_shimmer(t)
    inner3 = font_small.render("Мифический скин получен", True, vcol)
    screen.blit(inner3, (r3.centerx - inner3.get_width()//2, r3.y + 12))
    # радужная ракетка
    rp = pygame.Rect(r3.centerx - 9, r3.y + 46, 18, 46)
    rcol = rainbow_color(t*0.6)
    draw_aura(rp, rcol, layers=1, spread=6, alpha=60)
    draw_alpha_rect(rp, (*rcol, 245), radius=8)
    pygame.draw.rect(screen, WHITE, rp, 1, border_radius=8)
    draw_status_square(pygame.Rect(r3.right + 25, r3.y + 25, 50, 50), ach["rainbow"])

def draw_status_square(rect, unlocked):
    draw_alpha_rect(rect, (15,15,25,210), radius=8)
    if unlocked:
        pygame.draw.rect(screen, GREEN_OK, rect, 3, border_radius=8)
        x,y = rect.x, rect.y
        pygame.draw.line(screen, GREEN_OK, (x+12, y+26), (x+21, y+37), 5)
        pygame.draw.line(screen, GREEN_OK, (x+21, y+37), (x+38, y+13), 5)
    else:
        pygame.draw.rect(screen, RED, rect, 3, border_radius=8)
        x,y = rect.x, rect.y
        pygame.draw.line(screen, RED, (x+13, y+13), (x+37, y+37), 5)
        pygame.draw.line(screen, RED, (x+37, y+13), (x+13, y+37), 5)

def draw_game_screen(ticks):
    draw_sky_and_sun(ticks)
    # центральная линия
    for y in range(0, HEIGHT, 34):
        pygame.draw.rect(screen, (185,185,195), (WIDTH//2-2, y, 4, 16))
    # хвост
    if len(trail) > 1:
        tt = ticks*0.001
        for i,(tx,ty) in enumerate(trail):
            ratio = (i+1)/len(trail)
            radius = max(2, int(BALL_R*ratio*0.9))
            hue = (tt*0.8 + i*0.06) % 1.0
            r,g,b = colorsys.hsv_to_rgb(hue,1.0,1.0)
            pygame.draw.circle(screen, (int(r*255),int(g*255),int(b*255)),
                               (int(tx),int(ty)), radius)
    # мяч
    if serve_timer > 0 and state == "game" and not paused:
        sec_left = math.ceil(serve_timer/60)
        cnt = font_big.render(str(sec_left), True, WHITE)
        blit_center(cnt, WIDTH//2, HEIGHT//2+40)
    pygame.draw.circle(screen, WHITE, (int(ball_x), int(ball_y)), BALL_R)
    pygame.draw.circle(screen, CYAN, (int(ball_x), int(ball_y)), BALL_R, 2)

    c1 = skin_color(skin1_idx, ticks)
    c2 = skin_color(skin2_idx, ticks)
    # ауры для золотого/радужного
    r1 = pygame.Rect(30, int(p1_y), PADDLE_W, PADDLE_H)
    r2 = pygame.Rect(WIDTH-30-PADDLE_W, int(p2_y), PADDLE_W, PADDLE_H)
    if skin1_idx == 5:
        draw_aura(r1, gold_shimmer(ticks*0.001), layers=1, spread=6, alpha=70)
    elif skin1_idx == 6:
        draw_aura(r1, rainbow_color(ticks*0.001*0.6), layers=1, spread=6, alpha=60)
    if skin2_idx == 5:
        draw_aura(r2, gold_shimmer(ticks*0.001, 0.4), layers=1, spread=6, alpha=70)
    elif skin2_idx == 6:
        draw_aura(r2, rainbow_color(ticks*0.001*0.6, 0.3), layers=1, spread=6, alpha=60)
    pygame.draw.rect(screen, c1, (30, int(p1_y), PADDLE_W, PADDLE_H), border_radius=7)
    pygame.draw.rect(screen, c2, (WIDTH-30-PADDLE_W, int(p2_y), PADDLE_W, PADDLE_H), border_radius=7)

    # HUD
    right_name = "Игрок 2" if mode == "2p" else f"Бот ({DIFFICULTIES[bot_diff_index][0]})"
    s1 = font_med.render(f"Игрок 1: {score1}", True, c1)
    s2 = font_med.render(f"{score2} :{right_name}", True, c2)
    screen.blit(s1, (80, 14))
    screen.blit(s2, (WIDTH-30-s2.get_width(), 14))
    total_sec = int(match_time_ms//1000)
    timer = font_small.render(f"{total_sec//60:02d}:{total_sec%60:02d}", True, WHITE)
    blit_center(timer, WIDTH//2, 54)

    # кнопка паузы (три полоски) сверху слева
    for k in range(3):
        pygame.draw.rect(screen, WHITE, (PAUSE_RECT.x+10, PAUSE_RECT.y+14+k*10, PAUSE_RECT.w-20, 5), border_radius=2)

    # стрелки управления (если не пауза)
    if not paused:
        draw_game_arrow(P1_UP, "up")
        draw_game_arrow(P1_DOWN, "down")
        if mode == "2p":
            draw_game_arrow(P2_UP, "up")
            draw_game_arrow(P2_DOWN, "down")

    if paused:
        ov = pygame.Surface((WIDTH,HEIGHT), pygame.SRCALPHA)
        ov.fill((0,0,0,150))
        screen.blit(ov,(0,0))
        ptitle = font_title.render("ПАУЗА", True, WHITE)
        blit_center(ptitle, WIDTH//2, 160)
        texts = ["Продолжить игру", "Рестарт", "Выйти в меню"]
        for i, txt in enumerate(texts):
            draw_btn(PAUSE_BTNS[i], txt, font_med, bg=(200,200,200), fg=(20,20,20), alpha=170)

def draw_win_overlay(ticks):
    ov = pygame.Surface((WIDTH,HEIGHT), pygame.SRCALPHA)
    ov.fill((0,0,0,170))
    screen.blit(ov,(0,0))
    w_surf = font_big.render(winner_text, True, rainbow_color(ticks*0.0005))
    blit_center(w_surf, WIDTH//2, 230)
    draw_btn(WIN_MENU_BTN, "В меню", font_med)

def draw_notification(ticks):
    if notif_current is None:
        return
    H = 160
    W = 480
    target_y = 16
    if notif_phase == "in":
        u = min(1.0, notif_timer/0.5)
        y = -H + (target_y+H)*u
    elif notif_phase == "hold":
        y = target_y
    else:
        u = min(1.0, notif_timer/0.5)
        y = target_y - (target_y+H)*u
    rect = pygame.Rect(WIDTH//2 - W//2, int(y), W, H)
    draw_alpha_rect(rect, (18,18,28,235), radius=20)
    draw_static_rainbow_border(rect, radius=20, width=5)
    txt = font_med.render("Достижение получено", True, WHITE)
    blit_center(txt, rect.centerx, rect.y+18)
    # ракетка внутри
    p = pygame.Rect(rect.centerx-11, rect.y+58, 22, 78)
    t = ticks*0.001
    if notif_current == "gold":
        col = gold_shimmer(t)
    elif notif_current == "rainbow":
        col = rainbow_color(t*0.6)
    else:
        col = red_yin_shimmer(t)
    draw_aura(p, col, layers=1, spread=6, alpha=70)
    draw_alpha_rect(p, (*col, 245), radius=10)
    pygame.draw.rect(screen, WHITE, p, 2, border_radius=10)

# ===================== ЗАПУСК =====================
running = True
last_tap_time = 0

while running:
    dt = clock.tick(60)
    dt_sec = dt/1000.0
    ticks = pygame.time.get_ticks()
    taps = []

    # ---------- СОБЫТИЯ ----------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # --- КЛАВИАТУРА (для теста на ПК) ---
        if event.type == pygame.KEYDOWN:
            if state == "menu":
                if event.key == pygame.K_UP:
                    menu_index = (menu_index - 1) % 4; menu_selected = True
                elif event.key == pygame.K_DOWN:
                    menu_index = (menu_index + 1) % 4; menu_selected = True
                elif event.key in (pygame.K_z, pygame.K_RETURN):
                    menu_confirm()
            elif state == "target2p":
                if event.key == pygame.K_LEFT: target_score = max(TARGET_MIN, target_score-1)
                elif event.key == pygame.K_RIGHT: target_score = min(TARGET_MAX, target_score+1)
                elif event.key in (pygame.K_z, pygame.K_RETURN): target_confirm()
                elif event.key == pygame.K_ESCAPE: state = "menu"
            elif state == "accel":
                if event.key in (pygame.K_UP, pygame.K_DOWN): accel_choice = 1-accel_choice
                elif event.key in (pygame.K_z, pygame.K_RETURN): accel_confirm()
                elif event.key == pygame.K_ESCAPE: state = "target2p"
            elif state == "bot_diff":
                if event.key == pygame.K_UP:
                    bot_diff_index = (bot_diff_index-1)%3; bot_diff_selected=True
                elif event.key == pygame.K_DOWN:
                    bot_diff_index = (bot_diff_index+1)%3; bot_diff_selected=True
                elif event.key in (pygame.K_z, pygame.K_RETURN): bot_diff_confirm()
                elif event.key == pygame.K_ESCAPE: state = "menu"
            elif state == "bot_target":
                if event.key == pygame.K_LEFT: target_score = max(TARGET_MIN, target_score-1)
                elif event.key == pygame.K_RIGHT: target_score = min(TARGET_MAX, target_score+1)
                elif event.key in (pygame.K_z, pygame.K_RETURN): bot_target_confirm()
                elif event.key == pygame.K_ESCAPE: state = "bot_diff"
            elif state == "skin_menu":
                if event.key == pygame.K_a: p1_choice = (p1_choice-1)%7
                elif event.key == pygame.K_d: p1_choice = (p1_choice+1)%7
                elif event.key == pygame.K_LEFT: p2_choice = (p2_choice-1)%7
                elif event.key == pygame.K_RIGHT: p2_choice = (p2_choice+1)%7
                elif event.key in (pygame.K_RETURN, pygame.K_z): skin_confirm()
                elif event.key == pygame.K_ESCAPE: state = "menu"
            elif state == "exit_confirm":
                if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                    exit_choice = 1-exit_choice; exit_selected=True
                elif event.key in (pygame.K_z, pygame.K_RETURN): exit_confirm_action()
                elif event.key == pygame.K_ESCAPE: state = "menu"
            elif state == "game":
                if event.key == pygame.K_ESCAPE:
                    paused = not paused
                elif not paused:
                    if event.key == pygame.K_w: p1_dir = -1
                    elif event.key == pygame.K_s: p1_dir = 1
                    elif mode == "2p":
                        if event.key == pygame.K_UP: p2_dir = -1
                        elif event.key == pygame.K_DOWN: p2_dir = 1
            elif state == "win":
                if event.key in (pygame.K_z, pygame.K_RETURN, pygame.K_ESCAPE):
                    state = "menu"
            elif state == "achievements":
                if event.key in (pygame.K_ESCAPE, pygame.K_z, pygame.K_RETURN):
                    state = "menu"

        # --- МЫШЬ (ПК) ---
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if state == "game" and not paused:
                if PAUSE_RECT.collidepoint(pos):
                    if ticks - last_tap_time > 250:
                        paused = True; last_tap_time = ticks
                else:
                    if P1_UP.collidepoint(pos): p1_dir = -1
                    elif P1_DOWN.collidepoint(pos): p1_dir = 1
                    if mode == "2p":
                        if P2_UP.collidepoint(pos): p2_dir = -1
                        elif P2_DOWN.collidepoint(pos): p2_dir = 1
            else:
                taps.append(pos)
                last_tap_time = ticks

        # --- ПАЛЕЦ (ANDROID, мультитач) ---
        if event.type == pygame.FINGERDOWN:
            fx = int(event.x * WIDTH)
            fy = int(event.y * HEIGHT)
            pos = (fx, fy)
            if state == "game" and not paused:
                if PAUSE_RECT.collidepoint(pos):
                    if ticks - last_tap_time > 250:
                        paused = True; last_tap_time = ticks
                else:
                    if P1_UP.collidepoint(pos): p1_dir = -1
                    elif P1_DOWN.collidepoint(pos): p1_dir = 1
                    if mode == "2p":
                        if P2_UP.collidepoint(pos): p2_dir = -1
                        elif P2_DOWN.collidepoint(pos): p2_dir = 1
            else:
                if ticks - last_tap_time > 150:
                    taps.append(pos)
                    last_tap_time = ticks

    # ---------- ОБРАБОТКА ТАПОВ (UI) ----------
    for pos in taps:
        if state == "menu":
            if ACH_BTN_RECT.collidepoint(pos):
                if ach_btn_selected:
                    state = "achievements"
                else:
                    ach_btn_selected = True
                menu_selected = False
            else:
                ach_btn_selected = False
                hit_item = -1
                for i, r in enumerate(MENU_ITEM_RECTS):
                    if r.collidepoint(pos):
                        hit_item = i; break
                if hit_item >= 0:
                    if menu_index == hit_item and menu_selected:
                        menu_confirm()
                    else:
                        menu_index = hit_item
                        menu_selected = True
                else:
                    menu_selected = False

        elif state == "target2p":
            if BACK_RECT.collidepoint(pos):
                state = "menu"
            elif POINTS_LEFT.collidepoint(pos):
                target_score = max(TARGET_MIN, target_score-1)
            elif POINTS_RIGHT.collidepoint(pos):
                target_score = min(TARGET_MAX, target_score+1)
            elif CONFIRM_RECT.collidepoint(pos):
                target_confirm()

        elif state == "accel":
            if BACK_RECT.collidepoint(pos):
                state = "target2p"
            elif ACCEL_YES.collidepoint(pos):
                if accel_selected and accel_choice == 0:
                    accel_confirm()
                else:
                    accel_choice = 0; accel_selected = True
            elif ACCEL_NO.collidepoint(pos):
                if accel_selected and accel_choice == 1:
                    accel_confirm()
                else:
                    accel_choice = 1; accel_selected = True

        elif state == "bot_diff":
            if BACK_RECT.collidepoint(pos):
                state = "menu"
            else:
                hit = -1
                for i, r in enumerate(BOTDIFF_RECTS):
                    if r.collidepoint(pos):
                        hit = i; break
                if hit >= 0:
                    if bot_diff_selected and bot_diff_index == hit:
                        bot_diff_confirm()
                    else:
                        bot_diff_index = hit
                        bot_diff_selected = True

        elif state == "bot_target":
            if BACK_RECT.collidepoint(pos):
                state = "bot_diff"
            elif POINTS_LEFT.collidepoint(pos):
                target_score = max(TARGET_MIN, target_score-1)
            elif POINTS_RIGHT.collidepoint(pos):
                target_score = min(TARGET_MAX, target_score+1)
            elif CONFIRM_RECT.collidepoint(pos):
                bot_target_confirm()

        elif state == "skin_menu":
            if BACK_RECT.collidepoint(pos):
                state = "menu"
            elif SKIN_P1_LEFT.collidepoint(pos):
                p1_choice = (p1_choice-1) % 7
            elif SKIN_P1_RIGHT.collidepoint(pos):
                p1_choice = (p1_choice+1) % 7
            elif SKIN_P2_LEFT.collidepoint(pos):
                p2_choice = (p2_choice-1) % 7
            elif SKIN_P2_RIGHT.collidepoint(pos):
                p2_choice = (p2_choice+1) % 7
            elif SKIN_CONFIRM.collidepoint(pos):
                skin_confirm()

        elif state == "exit_confirm":
            if BACK_RECT.collidepoint(pos):
                state = "menu"
            elif EXIT_YES.collidepoint(pos):
                if exit_selected and exit_choice == 0:
                    exit_confirm_action()
                else:
                    exit_choice = 0; exit_selected = True
            elif EXIT_NO.collidepoint(pos):
                if exit_selected and exit_choice == 1:
                    exit_confirm_action()
                else:
                    exit_choice = 1; exit_selected = True

        elif state == "game" and paused:
            if PAUSE_BTNS[0].collidepoint(pos):
                paused = False
            elif PAUSE_BTNS[1].collidepoint(pos):
                reset_match()
                paused = False
                state = "game"
            elif PAUSE_BTNS[2].collidepoint(pos):
                paused = False
                state = "menu"

        elif state == "win":
            if BACK_RECT.collidepoint(pos) or WIN_MENU_BTN.collidepoint(pos):
                state = "menu"

        elif state == "achievements":
            if BACK_RECT.collidepoint(pos):
                state = "menu"

    if skin_error_timer > 0:
        skin_error_timer = max(0.0, skin_error_timer - dt_sec)

    # ---------- ЛОГИКА ----------
    if state == "game" and not paused:
        match_time_ms += dt
        # ракетка 1
        p1_y += p1_dir * p1_speed
        if p1_y <= 0:
            p1_y = 0; p1_dir = 1
        elif p1_y >= HEIGHT - PADDLE_H:
            p1_y = HEIGHT - PADDLE_H; p1_dir = -1
        # ракетка 2 / бот
        if mode == "2p":
            p2_y += p2_dir * p2_speed
            if p2_y <= 0:
                p2_y = 0; p2_dir = 1
            elif p2_y >= HEIGHT - PADDLE_H:
                p2_y = HEIGHT - PADDLE_H; p2_dir = -1
        else:
            bot_timer -= 1
            if bot_timer <= 0:
                err = random.uniform(-bot_err, bot_err)
                if serve_timer <= 0 and ball_vx > 0:
                    if bot_pred:
                        t_hit = (WIDTH - 30 - PADDLE_W - ball_x) / ball_vx if ball_vx != 0 else 0
                        if t_hit < 0: t_hit = 0
                        py = ball_y + ball_vy * t_hit
                        span = HEIGHT - 2*BALL_R
                        py = (py - BALL_R) % (2*span)
                        if py > span:
                            py = 2*span - py
                        py += BALL_R
                    else:
                        py = ball_y
                elif serve_timer <= 0 and ball_vx < 0:
                    py = HEIGHT//2; err = 0
                else:
                    py = HEIGHT//2
                bot_target = py + err
                bot_timer = bot_delay
            center_y = p2_y + PADDLE_H/2
            if center_y < bot_target - 6:
                p2_y += bot_speed
            elif center_y > bot_target + 6:
                p2_y -= bot_speed
            if p2_y < 0: p2_y = 0
            if p2_y > HEIGHT - PADDLE_H: p2_y = HEIGHT - PADDLE_H

        # мяч
        if serve_timer > 0:
            serve_timer -= 1
            ball_x = WIDTH//2; ball_y = HEIGHT//2
            trail.clear()
            if serve_timer == 0:
                direction = random.choice([-1,1])
                angle = random.uniform(-0.55, 0.55)
                ball_vx = direction * ball_speed * math.cos(angle)
                ball_vy = ball_speed * math.sin(angle)
        else:
            ball_x += ball_vx
            ball_y += ball_vy
            trail.append((ball_x, ball_y))
            if len(trail) > 14:
                trail.pop(0)
            if ball_y - BALL_R <= 0:
                ball_y = BALL_R; ball_vy = abs(ball_vy); sound_wall.play()
            elif ball_y + BALL_R >= HEIGHT:
                ball_y = HEIGHT - BALL_R; ball_vy = -abs(ball_vy); sound_wall.play()

            ball_rect = pygame.Rect(ball_x-BALL_R, ball_y-BALL_R, BALL_R*2, BALL_R*2)
            p1_rect = pygame.Rect(30, int(p1_y), PADDLE_W, PADDLE_H)
            p2_rect = pygame.Rect(WIDTH-30-PADDLE_W, int(p2_y), PADDLE_W, PADDLE_H)

            if ball_vx < 0 and ball_rect.colliderect(p1_rect):
                hit_pos = (ball_y - (p1_y + PADDLE_H/2)) / (PADDLE_H/2)
                hit_pos = max(-1.0, min(1.0, hit_pos))
                angle = hit_pos * 0.9
                ball_speed = min(ball_speed + 0.7, 18.0)
                ball_vx = abs(ball_speed * math.cos(angle))
                ball_vy = ball_speed * math.sin(angle)
                ball_x = 30 + PADDLE_W + BALL_R + 1
                sound_bounce.play()
                if accel_mode:
                    p1_speed = min(p1_speed + 0.25, 12.0)
                    p2_speed = min(p2_speed + 0.25, 12.0)

            if ball_vx > 0 and ball_rect.colliderect(p2_rect):
                hit_pos = (ball_y - (p2_y + PADDLE_H/2)) / (PADDLE_H/2)
                hit_pos = max(-1.0, min(1.0, hit_pos))
                angle = hit_pos * 0.9
                ball_speed = min(ball_speed + 0.7, 18.0)
                ball_vx = -abs(ball_speed * math.cos(angle))
                ball_vy = ball_speed * math.sin(angle)
                ball_x = WIDTH - 30 - PADDLE_W - BALL_R - 1
                sound_bounce.play()
                if accel_mode:
                    p1_speed = min(p1_speed + 0.25, 12.0)
                    p2_speed = min(p2_speed + 0.25, 12.0)

            # гол в левые ворота
            if ball_x - BALL_R <= 0:
                score2 += 1
                sound_goal.play()
                if score2 >= target_score:
                    if mode == "bot":
                        winner_text = f"Бот ({DIFFICULTIES[bot_diff_index][0]}) победил!"
                    else:
                        winner_text = "Победил Игрок 2!"
                    state = "win"
                else:
                    ball_x = WIDTH//2; ball_y = HEIGHT//2
                    ball_vx = 0; ball_vy = 0
                    ball_speed = BASE_BALL_SPEED
                    serve_timer = 180
                    trail.clear()
                    if accel_mode:
                        p1_speed = BASE_PADDLE_SPEED
                        p2_speed = BASE_PADDLE_SPEED

            # гол в правые ворота
            elif ball_x + BALL_R >= WIDTH:
                score1 += 1
                sound_goal.play()
                if score1 >= target_score:
                    if mode == "bot":
                        winner_text = f"Игрок 1 победил Бота ({DIFFICULTIES[bot_diff_index][0]})!"
                        check_bot_win_unlocks()
                    else:
                        winner_text = "Победил Игрок 1!"
                    state = "win"
                else:
                    ball_x = WIDTH//2; ball_y = HEIGHT//2
                    ball_vx = 0; ball_vy = 0
                    ball_speed = BASE_BALL_SPEED
                    serve_timer = 180
                    trail.clear()
                    if accel_mode:
                        p1_speed = BASE_PADDLE_SPEED
                        p2_speed = BASE_PADDLE_SPEED

    update_notif(dt_sec)

    # ---------- ОТРИСОВКА ----------
    if state == "menu":
        draw_menu(ticks)
    elif state == "target2p":
        draw_points_screen(ticks, "Режим 2 игроков")
    elif state == "accel":
        draw_accel_screen(ticks)
    elif state == "bot_diff":
        draw_bot_diff_screen(ticks)
    elif state == "bot_target":
        draw_points_screen(ticks, "Против бота")
    elif state == "skin_menu":
        draw_skin_menu(ticks)
    elif state == "exit_confirm":
        draw_exit_confirm(ticks)
    elif state == "achievements":
        draw_achievements_screen(ticks, dt_sec)
    elif state in ("game", "win"):
        draw_game_screen(ticks)
        if state == "win":
            draw_win_overlay(ticks)
            draw_back_x()

    draw_notification(ticks)
    pygame.display.flip()

pygame.quit()
