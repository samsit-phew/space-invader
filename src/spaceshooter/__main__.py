#!/usr/bin/python3

# =============================================================================
#                       SPACE SHOOTER 
# =============================================================================

import pygame
import random
import sys
import json


pygame.init()
pygame.mixer.init()

# ─── Screen & display ────────────────────────────────────────────────────────
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 500
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Space Shooter")

# ─── Load icon ───────────────────────────────────────────────────────────────
try:
    icon = pygame.image.load("assets/ufo.png")
    pygame.display.set_icon(icon)
except:
    pass

# ─── Load images (with fallback) ─────────────────────────────────────────────
try:
    img_player = pygame.image.load("assets/pictures/player.png")
    img_enemy  = pygame.image.load("assets/pictures/enemy.png")
    img_bullet = pygame.image.load("assets/pictures/bullet.png")
    img_bg     = pygame.image.load("assets/pictures/background.png")
except:
    img_player = pygame.Surface((48, 64)); img_player.fill((80,180,255))
    img_enemy  = pygame.Surface((40, 50)); img_enemy.fill((220,60,60))
    img_bullet = pygame.Surface((6, 18));  img_bullet.fill((0,220,255))
    img_bg     = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); img_bg.fill((8,8,30))

img_bullet = pygame.transform.scale(img_bullet, (8, 24))

# ─── Sounds ──────────────────────────────────────────────────────────────────
try:
    snd_laser     = pygame.mixer.Sound("assets/sounds/laser.wav")
    snd_explosion = pygame.mixer.Sound("assets/sounds/explosion.wav")
    pygame.mixer.music.load("assets/sounds/background.wav")
    pygame.mixer.music.set_volume(0.4)
    pygame.mixer.music.play(-1)
except:
    snd_laser = snd_explosion = None

# ─── Fonts ───────────────────────────────────────────────────────────────────
try:
    font_path = "HurmitNerdFont-Italic.otf"
    font_score = pygame.font.Font(font_path, 18)
    font_big   = pygame.font.Font(font_path, 64)
    font_small = pygame.font.Font(font_path, 22)
    font_samsit  = pygame.font.Font(font_path, 24)  # ← SMALLER for samsit-sama
except:
    font_score = pygame.font.SysFont("arial", 28)
    font_big   = pygame.font.SysFont("arial", 64, bold=True)
    font_small = pygame.font.SysFont("arial", 22)
    font_samsit  = pygame.font.SysFont("arial", 24)  # ← SMALLER

# ─── Game variables ──────────────────────────────────────────────────────────
clock = pygame.time.Clock()

player_x = SCREEN_WIDTH // 2 - img_player.get_width() // 2
player_y = SCREEN_HEIGHT - 100
original_speed = 5.5
player_speed = original_speed
player_health = 200
player_score = 0


kill_mode_usage_Count = 0

lasers    = []
enemies   = []
particles = []

game_over = False
paused    = False

# R regen
r_press_start = 0
r_held_time = 0
health_msg_timer = 0
health_msg_active = False

# Q speed (triple lasers when active!)
speed_boost_active = False
speed_boost_timer = 0
speed_msg_active = False
speed_msg_timer = 0



# HIGH SCORE

try:
    with open("high_score.json", "r") as data:
        DATA_JSON = json.load(data)
        HIGH_SCORE = DATA_JSON["HIGH_SCORE"]
except:
    HIGH_SCORE = 0
# ─── Helpers ─────────────────────────────────────────────────────────────────
def draw_text(txt, x, y, font=font_score, color=(255,255,255)):
    surf = font.render(txt, True, color)
    screen.blit(surf, (x, y))

def handle_r_regen(keys):
    global r_press_start, r_held_time, health_msg_timer
    global health_msg_active, player_health
    t = pygame.time.get_ticks()

    if keys[pygame.K_r]:
        if r_press_start == 0:
            r_press_start = t
        r_held_time = t - r_press_start

        if r_held_time >= 5000:
            player_health = min(200, player_health + 10)
            health_msg_active = True
            health_msg_timer = t
            r_press_start = 0
            r_held_time = 0
    else:
        r_press_start = 0
        r_held_time = 0

    if health_msg_active and t - health_msg_timer >= 4000:
        health_msg_active = False

def handle_q_speed(event):
    global speed_boost_active,kill_mode_usage_Count, speed_boost_timer, speed_msg_active, speed_msg_timer, player_health, player_speed
    if event.type == pygame.KEYDOWN and event.key == pygame.K_q and not game_over:
        if player_health >= 20 and not speed_boost_active:
            player_health -= 20
            player_health -= kill_mode_usage_Count * 10
            kill_mode_usage_Count += 1
            player_speed = original_speed + 3
            speed_boost_active = True
            speed_boost_timer = pygame.time.get_ticks()
            speed_msg_active = True
            speed_msg_timer = speed_boost_timer

def spawn_enemy():
    x = random.randint(20, SCREEN_WIDTH - img_enemy.get_width() - 20)
    enemies.append({'x': x, 'y': -60, 'speed': random.uniform(1.8, 3.4), 'health': 60})

def create_explosion(x, y):
    for _ in range(12):
        particles.append({
            'x': x + random.randint(-12,12),
            'y': y + random.randint(-12,12),
            'vx': random.uniform(-2.5, 2.5),
            'vy': random.uniform(-3, 1),
            'life': random.randint(18, 34),
            'color': (random.randint(180,255), random.randint(80,180), 20)
        })

def shoot_triple_lasers(px, py):
    """Shoot 3 parallel lasers when in speed boost mode"""
    center_x = px + img_player.get_width()//2
    lasers.append({'x': center_x - 16, 'y': py - 8, 'speed': 9})
    lasers.append({'x': center_x - 4,  'y': py - 8, 'speed': 9})
    lasers.append({'x': center_x + 8,  'y': py - 8, 'speed': 9})
    if snd_laser: snd_laser.play()

# ─── Main loop ───────────────────────────────────────────────────────────────
running = True
shoot_cooldown = 0

while running:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        handle_q_speed(event)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                paused = not paused
            if event.key == pygame.K_r and game_over:
                player_health = 200
                player_score = 0
                player_x = SCREEN_WIDTH // 2 - img_player.get_width() // 2
                player_y = SCREEN_HEIGHT - 100
                player_speed = original_speed
                lasers.clear()
                enemies.clear()
                particles.clear()
                speed_boost_active = False
                game_over = False

    if paused:
        draw_text("PAUSED", 220, 200, font_big, (200, 220, 255))
        draw_text("ESC to resume", 210, 280, font_small, (180, 200, 255))
        pygame.display.flip()
        continue

    if not game_over:
        keys = pygame.key.get_pressed()
        handle_r_regen(keys)

        # Movement
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  player_x -= player_speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: player_x += player_speed
        if keys[pygame.K_w] or keys[pygame.K_UP]:    player_y -= player_speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  player_y += player_speed

        player_x = max(0, min(SCREEN_WIDTH - img_player.get_width(), player_x))
        player_y = max(0, min(SCREEN_HEIGHT - img_player.get_height(), player_y))

        # Shooting - TRIPLE LASERS IN SPEED BOOST MODE! 🔥
        shoot_cooldown = max(0, shoot_cooldown - 1)
        if (keys[pygame.K_SPACE]  or keys[pygame.K_e] or keys[pygame.K_j]) and shoot_cooldown <= 0:
            if speed_boost_active:
                shoot_triple_lasers(player_x, player_y)  # ← 3 LASERS!
                shoot_cooldown = 8  # faster firing in boost mode
            else:
                lasers.append({
                    'x': player_x + img_player.get_width()//2 - 4,
                    'y': player_y - 8,
                    'speed': 9
                })
                shoot_cooldown = 12
            if snd_laser: snd_laser.play()

        # Spawn
        if random.random() < 0.018:
            spawn_enemy()

        # Update lasers
        for l in lasers[:]:
            l['y'] -= l['speed']
            if l['y'] < -30: lasers.remove(l)

        # Update enemies & collisions
        for e in enemies[:]:
            e['y'] += e['speed']
            er = pygame.Rect(e['x'], e['y'], img_enemy.get_width(), img_enemy.get_height())

            # Laser hit
            for l in lasers[:]:
                lr = pygame.Rect(l['x'], l['y'], 8, 24)
                if lr.colliderect(er):
                    lasers.remove(l)
                    e['health'] -= 35
                    if e['health'] <= 0:
                        enemies.remove(e)
                        player_score += 30
                        # helth gain after kill
                        if speed_boost_active:
                            player_health += 5 
                        player_health += 5
                        create_explosion(e['x'] + 20, e['y'] + 25)
                        if snd_explosion: snd_explosion.play()
                    break

            # Player hit by enemy
            pr = pygame.Rect(player_x, player_y, img_player.get_width(), img_player.get_height())
            if er.colliderect(pr):
                player_health -= 40
                enemies.remove(e)
                create_explosion(e['x'] + 20, e['y'] + 25)
                if snd_explosion: snd_explosion.play()
                if player_health <= 0:
                    game_over = True

            if e['y'] > SCREEN_HEIGHT + 40:
                enemies.remove(e)

        # Particles
        for p in particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
            if p['life'] <= 0:
                particles.remove(p)

        # Speed boost timeout
        t = pygame.time.get_ticks()
        if speed_boost_active and t - speed_boost_timer >= 10000:
            player_speed = original_speed
            speed_boost_active = False

        if speed_msg_active and t - speed_msg_timer >= 2000:  # ← 2 seconds only
            speed_msg_active = False

    # ── Draw ─────────────────────────────────────────────────────────────────
    screen.blit(img_bg, (0, 0))

    for p in particles:
        pygame.draw.circle(screen, p['color'], (int(p['x']), int(p['y'])), max(2, p['life']//8))

    if not game_over:
        for l in lasers:
            screen.blit(img_bullet, (l['x'], l['y']))
        for e in enemies:
            screen.blit(img_enemy, (e['x'], e['y']))
        screen.blit(img_player, (player_x, player_y))

    # HUD
    draw_text(f"SCORE {player_score:04d}", 12, 8, color=(240,240,180))
    draw_text(f"HIGH SCORE {HIGH_SCORE:04d}", 12, 24, color=(240,240,180))
    draw_text(f"HEALTH {max(0, player_health)}", 12, 42, color=(120,255,140))

    # R regen progress bar
    if r_held_time > 0:
        prog = min(100, (r_held_time / 5000) * 100)
        col = (255,255,0) if prog < 100 else (0,255,100)
        bx, by = 200, SCREEN_HEIGHT - 42
        bw, bh = 200, 6
        fill = int(bw * (prog / 100))
        pygame.draw.rect(screen, (40,40,40),   (bx, by, bw, bh))
        pygame.draw.rect(screen, col,          (bx, by, fill, bh))
        pygame.draw.rect(screen, (255,255,255), (bx, by, bw, bh), 1)

    # Messages 
    if health_msg_active:
        draw_text("Samsit-sama blessed you", 150, SCREEN_HEIGHT - 80, font_samsit, (180, 255, 220))  # ← SMALLER & SIMPLE

    if speed_msg_active:
        draw_text("speed for 10 seconds granted", 180, SCREEN_HEIGHT - 140, font_score, (255, 220, 100))

    if speed_boost_active:
        sec_left = max(0, (10000 - (t - speed_boost_timer)) / 1000)
        draw_text(f"KILL MODE : {sec_left:.1f}s", 300, 10, font_small, (255, 200, 100))

    if game_over:
        draw_text("GAME OVER", 80, 160, font_big, (255,60,60))
        draw_text(f"FINAL SCORE: {player_score}", 140, 250, font_score, (220,220,255))
        with open("high_score.json", "w") as data:
            higx = max(player_score,HIGH_SCORE)
            DATA_JSON = {
                "HIGH_SCORE": higx 
                }
            json.dump(DATA_JSON, data)
        draw_text("press R to restart", 140, 310, font_small, (180,220,255))

    if paused:
        draw_text("PAUSED", 220, 200, font_big, (200, 220, 255))
        draw_text("ESC to resume", 210, 280, font_small, (180, 200, 255))

    pygame.display.flip()

pygame.mixer.music.stop()
pygame.quit()
sys.exit()
