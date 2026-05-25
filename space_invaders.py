import pygame
import random
import math
import sys

# ── 初始化 ────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 800, 900
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("⭐ 外星人入侵 ⭐")
clock = pygame.time.Clock()
FPS = 60

# ── 颜色 ──────────────────────────────────────────────
BLACK   = (0, 0, 0)
WHITE   = (255, 255, 255)
RED     = (255, 60, 60)
GREEN   = (60, 255, 60)
BLUE    = (60, 120, 255)
YELLOW  = (255, 255, 60)
CYAN    = (60, 255, 255)
PURPLE  = (200, 60, 255)
ORANGE  = (255, 160, 40)
DIM_WHITE = (100, 100, 120)

# ── 字体 ──────────────────────────────────────────────
def make_font(size):
    return pygame.font.Font(None, size)

font_large   = make_font(72)
font_medium  = make_font(48)
font_small   = make_font(28)
font_tiny    = make_font(20)

def draw_text(text, font, color, x, y, center=True, shadow=True):
    if shadow:
        s = font.render(text, True, (0, 0, 0))
        sr = s.get_rect()
        if center: sr.center = (x + 2, y + 2)
        else: sr.topleft = (x + 2, y + 2)
        screen.blit(s, sr)
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    if center: rect.center = (x, y)
    else: rect.topleft = (x, y)
    screen.blit(surf, rect)

# ── 星空背景 ──────────────────────────────────────────
class Star:
    def __init__(self):
        self.reset(random.randint(0, HEIGHT))

    def reset(self, y=None):
        self.x = random.randint(0, WIDTH)
        self.y = y if y is not None else 0
        self.speed = random.uniform(0.5, 3.0)
        self.size = random.uniform(0.5, 2.5)
        self.brightness = random.randint(60, 220)
        self.twinkle_speed = random.uniform(0.02, 0.08)
        self.twinkle_offset = random.uniform(0, math.pi * 2)

stars = [Star() for _ in range(150)]

def update_stars():
    for star in stars:
        star.y += star.speed
        if star.y > HEIGHT:
            star.reset(0)
        flicker = math.sin(pygame.time.get_ticks() * star.twinkle_speed + star.twinkle_offset)
        star.render_brightness = int(star.brightness * (0.6 + 0.4 * flicker))

def draw_stars():
    for star in stars:
        c = star.render_brightness
        pygame.draw.circle(screen, (c, c, c + 20), (int(star.x), int(star.y)), star.size)

# ── 粒子爆炸 ──────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color, count=20):
        self.particles = []
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 6)
            self.particles.append({
                'x': x, 'y': y,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'life': random.randint(15, 40),
                'max_life': 40,
                'color': color,
                'size': random.uniform(1, 4)
            })

    def update(self):
        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['vy'] += 0.1
            p['life'] -= 1
            if p['life'] <= 0:
                self.particles.remove(p)

    def draw(self):
        for p in self.particles:
            alpha = p['life'] / p['max_life']
            r, g, b = p['color']
            color = (int(r * alpha), int(g * alpha), int(b * alpha))
            pygame.draw.circle(screen, color, (int(p['x']), int(p['y'])), p['size'] * alpha)

    @property
    def alive(self):
        return len(self.particles) > 0

particles = []

# ── 简单音效（用 math.sin 生成） ──────────────────────
def make_sound(freq, duration, volume=0.3, wave='square'):
    sample_rate = 22050
    n_samples = int(sample_rate * duration)
    import numpy as np
    t = np.linspace(0, duration, n_samples, False)
    if wave == 'square':
        arr = np.sign(np.sin(2 * np.pi * freq * t))
    elif wave == 'sawtooth':
        arr = 2 * (t * freq - np.floor(t * freq + 0.5))
    else:
        arr = np.sin(2 * np.pi * freq * t)
    arr = (arr * volume * 32767).astype(np.int16)
    stereo = np.column_stack((arr, arr))
    sound = pygame.sndarray.make_sound(stereo)
    return sound

def make_explosion_sound():
    import numpy as np
    sample_rate = 22050
    duration = 0.25
    n_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, n_samples, False)
    noise = np.random.uniform(-1, 1, n_samples)
    envelope = np.exp(-t * 15)
    arr = (noise * envelope * 0.3 * 32767).astype(np.int16)
    stereo = np.column_stack((arr, arr))
    return pygame.sndarray.make_sound(stereo)

try:
    import numpy as np
    shoot_sound   = make_sound(800, 0.06, 0.2, 'square')
    hit_sound     = make_explosion_sound()
    player_die    = make_sound(60, 0.4, 0.4, 'sawtooth')
    powerup_sound = make_sound(600, 0.15, 0.25, 'square')
    SOUND_OK = True
except ImportError:
    SOUND_OK = False

def play_sound(sound):
    if SOUND_OK:
        sound.play()

# ── 玩家 ──────────────────────────────────────────────
class Player:
    def __init__(self):
        self.width = 48
        self.height = 40
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - 80
        self.speed = 7
        self.cooldown = 0
        self.cooldown_max = 20
        self.lives = 3
        self.invincible = 0
        self.power_level = 1  # 1=单发, 2=双发, 3=三发

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        self.x = max(0, min(WIDTH - self.width, self.x))
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.invincible > 0:
            self.invincible -= 1

    def shoot(self):
        if self.cooldown > 0:
            return []
        self.cooldown = self.cooldown_max
        bullets = []
        cx = self.x + self.width // 2
        ty = self.y
        if self.power_level >= 1:
            bullets.append(Bullet(cx, ty, -10, CYAN, 'player'))
        if self.power_level >= 2:
            bullets.append(Bullet(cx - 10, ty + 8, -10, CYAN, 'player'))
            bullets.append(Bullet(cx + 10, ty + 8, -10, CYAN, 'player'))
        if self.power_level >= 3:
            bullets.append(Bullet(cx - 18, ty + 14, -10, CYAN, 'player'))
            bullets.append(Bullet(cx + 18, ty + 14, -10, CYAN, 'player'))
        play_sound(shoot_sound)
        return bullets

    def hit(self):
        if self.invincible > 0:
            return False
        self.lives -= 1
        self.invincible = 90  # 1.5秒无敌
        self.power_level = max(1, self.power_level - 1)
        particles.append(Particle(self.x + self.width // 2, self.y + self.height // 2, BLUE, 30))
        play_sound(player_die)
        return True

    def draw(self):
        if self.invincible > 0 and self.invincible % 6 < 3:
            return  # 闪烁效果
        x, y = int(self.x), int(self.y)
        w, h = self.width, self.height
        # 引擎火焰
        flicker = random.randint(8, 18)
        pygame.draw.polygon(screen, ORANGE,
            [(x + 12, y + h), (x + w // 2, y + h + flicker), (x + w - 12, y + h)])
        pygame.draw.polygon(screen, YELLOW,
            [(x + 18, y + h), (x + w // 2, y + h + flicker - 4), (x + w - 18, y + h)])
        # 机身
        pygame.draw.polygon(screen, (30, 140, 255), [
            (x + w // 2, y),       # 顶部尖端
            (x + w - 6, y + h - 8), # 右下
            (x + w // 2 + 4, y + h - 16),
            (x + w // 2 - 4, y + h - 16),
            (x + 6, y + h - 8),    # 左下
        ])
        # 驾驶舱发光
        cockpit_color = (180, 220, 255)
        pygame.draw.ellipse(screen, cockpit_color, (x + w // 2 - 7, y + 10, 14, 10))
        # 机翼装饰线
        pygame.draw.line(screen, (100, 180, 255), (x + w // 2, y + 8),
                         (x + w // 2, y + h - 10), 2)

# ── 子弹 ──────────────────────────────────────────────
class Bullet:
    def __init__(self, x, y, vy, color, owner):
        self.x = x
        self.y = y
        self.vy = vy
        self.color = color
        self.owner = owner  # 'player' or 'alien'
        self.width = 4
        self.height = 12

    def update(self):
        self.y += self.vy

    def off_screen(self):
        return self.y < -20 or self.y > HEIGHT + 20

    def draw(self):
        if self.owner == 'player':
            # 玩家子弹：发光矩形
            for i in range(3):
                alpha = 255 - i * 80
                r, g, b = self.color
                c = (min(255, r * (3 - i) // 3), min(255, g * (3 - i) // 3), min(255, b * (3 - i) // 3))
                pygame.draw.rect(screen, c,
                    (self.x - self.width // 2 + i, self.y - i * 2, self.width - i * 2, self.height))
        else:
            # 外星子弹：红色火球
            pygame.draw.circle(screen, RED, (int(self.x), int(self.y)), 5)
            pygame.draw.circle(screen, (255, 200, 100), (int(self.x), int(self.y)), 3)

# ── 外星人 ────────────────────────────────────────────
ALIEN_TYPES = {
    'top':    {'color': (255, 80, 80),   'score': 30, 'shape': 'squid'},
    'middle': {'color': (80, 200, 255),  'score': 20, 'shape': 'crab'},
    'bottom': {'color': (120, 255, 80),  'score': 10, 'shape': 'octopus'},
}

class Alien:
    def __init__(self, x, y, alien_type):
        self.x = x
        self.y = y
        self.type = alien_type
        self.color = ALIEN_TYPES[alien_type]['color']
        self.score = ALIEN_TYPES[alien_type]['score']
        self.shape = ALIEN_TYPES[alien_type]['shape']
        self.alive = True
        self.anim_frame = 0
        self.anim_timer = 0

    def update(self):
        self.anim_timer += 1
        if self.anim_timer > 20:
            self.anim_timer = 0
            self.anim_frame = 1 - self.anim_frame

    def draw(self):
        if not self.alive:
            return
        x, y = int(self.x), int(self.y)
        c = self.color
        dark = (c[0] // 2, c[1] // 2, c[2] // 2)
        light = (min(255, c[0] + 80), min(255, c[1] + 80), min(255, c[2] + 80))

        if self.shape == 'squid':
            # 鱿鱼型（上排精英）
            eye_offset = 2 if self.anim_frame else -2
            pygame.draw.ellipse(screen, c, (x + 8, y + 18, 20, 18))
            pygame.draw.ellipse(screen, c, (x, y + 12, 14, 14))
            pygame.draw.ellipse(screen, c, (x + 22, y + 12, 14, 14))
            pygame.draw.rect(screen, c, (x + 10, y, 20, 20))
            # 眼睛
            pygame.draw.circle(screen, WHITE, (x + 15 + eye_offset, y + 10), 6)
            pygame.draw.circle(screen, WHITE, (x + 27 + eye_offset, y + 10), 6)
            pygame.draw.circle(screen, BLACK, (x + 16 + eye_offset, y + 10), 3)
            pygame.draw.circle(screen, BLACK, (x + 28 + eye_offset, y + 10), 3)

        elif self.shape == 'crab':
            # 螃蟹型（中排）
            arm_offset = 3 if self.anim_frame else -3
            pygame.draw.ellipse(screen, c, (x + 6, y + 8, 24, 24))
            pygame.draw.ellipse(screen, c, (x - 2, y + 16 + arm_offset, 14, 8))
            pygame.draw.ellipse(screen, c, (x + 24, y + 16 - arm_offset, 14, 8))
            pygame.draw.circle(screen, WHITE, (x + 12, y + 16), 5)
            pygame.draw.circle(screen, WHITE, (x + 22, y + 16), 5)
            pygame.draw.circle(screen, BLACK, (x + 13, y + 17), 2)
            pygame.draw.circle(screen, BLACK, (x + 23, y + 17), 2)

        else:
            # 章鱼型（下排）
            tent_offset = 2 if self.anim_frame else -2
            pygame.draw.ellipse(screen, c, (x + 8, y + 4, 20, 22))
            pygame.draw.ellipse(screen, c, (x + 4, y + 20, 8, 8 + tent_offset))
            pygame.draw.ellipse(screen, c, (x + 14, y + 20, 8, 8 - tent_offset))
            pygame.draw.ellipse(screen, c, (x + 24, y + 20, 8, 8 + tent_offset))
            pygame.draw.circle(screen, WHITE, (x + 13, y + 12), 4)
            pygame.draw.circle(screen, WHITE, (x + 23, y + 12), 4)
            pygame.draw.circle(screen, BLACK, (x + 14, y + 13), 2)
            pygame.draw.circle(screen, BLACK, (x + 24, y + 13), 2)

# ── 护盾 ──────────────────────────────────────────────
class Shield:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 80
        self.height = 30
        self.blocks = [[True] * 10 for _ in range(5)]

    def hit(self, px, py):
        bx = int((px - self.x) / (self.width / 10))
        by = int((py - self.y) / (self.height / 5))
        if 0 <= bx < 10 and 0 <= by < 5:
            if self.blocks[by][bx]:
                self.blocks[by][bx] = False
                return True
        return False

    def draw(self):
        for row in range(5):
            for col in range(10):
                if self.blocks[row][col]:
                    bx = self.x + col * (self.width / 10)
                    by = self.y + row * (self.height / 5)
                    bw, bh = self.width / 10, self.height / 5
                    if row == 0:
                        c = (100, 200, 255)
                    else:
                        c = (60, 140, 200)
                    pygame.draw.rect(screen, c, (bx + 1, by + 1, bw - 2, bh - 2))

# ── 能量道具 ──────────────────────────────────────────
class PowerUp:
    def __init__(self, x, y, ptype):
        self.x = x
        self.y = y
        self.vy = 3
        self.type = ptype  # 'rapid', 'spread', 'life'
        if ptype == 'rapid':
            self.color = YELLOW
            self.label = 'R'
        elif ptype == 'spread':
            self.color = PURPLE
            self.label = 'S'
        else:
            self.color = GREEN
            self.label = '+'

    def update(self):
        self.y += self.vy

    def off_screen(self):
        return self.y > HEIGHT + 30

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), 14)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 14, 1)
        draw_text(self.label, font_small, BLACK, int(self.x), int(self.y) + 1, center=True, shadow=False)

# ── 游戏状态管理 ──────────────────────────────────────
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.player = Player()
        self.bullets = []
        self.aliens = []
        self.shields = []
        self.powerups = []
        self.score = 0
        self.high_score = 0
        self.level = 1
        self.state = 'START'  # START, PLAYING, GAME_OVER
        self.alien_dir = 1
        self.alien_speed = 0.5
        self.alien_move_timer = 0
        self.alien_shoot_timer = 0
        self.alien_shoot_interval = 60
        self.wave_clear_timer = 0
        self.screen_shake = 0
        self.transition_timer = 0
        self.difficulty = 1.0

    def spawn_aliens(self):
        self.aliens.clear()
        rows = [('top', 3), ('middle', 2), ('bottom', 2)]
        start_y = 80
        for alien_type, count in rows:
            for row in range(count):
                for col in range(10):
                    x = 60 + col * 68
                    y = start_y + row * 55
                    if alien_type == 'top':
                        y_val = start_y
                        real_y = y - start_y // 2
                    elif alien_type == 'middle':
                        y_val = start_y + 110
                        real_y = y_val
                    else:
                        y_val = start_y + 220
                        real_y = y_val
                    actual_y = start_y
                    if alien_type == 'top':
                        actual_y = start_y
                    elif alien_type == 'middle':
                        actual_y = start_y + 110
                    else:
                        actual_y = start_y + 200
                    self.aliens.append(Alien(x, actual_y + row * 55, alien_type))

    def spawn_shields(self):
        self.shields.clear()
        positions = [100, 260, 420, 580]
        for px in positions:
            self.shields.append(Shield(px, HEIGHT - 200))

    def start_game(self):
        self.reset()
        self.player = Player()
        self.score = 0
        self.level = 1
        self.difficulty = 1.0
        self.spawn_aliens()
        self.spawn_shields()
        self.state = 'PLAYING'

    def update(self):
        if self.state == 'START':
            self.transition_timer += 1
            return

        if self.state == 'GAME_OVER':
            self.transition_timer += 1
            return

        # 屏幕震动衰减
        if self.screen_shake > 0:
            self.screen_shake -= 1

        # 玩家
        self.player.update()
        if self.player.invincible > 0:
            self.player.invincible -= 1

        # 子弹更新
        for b in self.bullets[:]:
            b.update()
            if b.off_screen():
                self.bullets.remove(b)

        # 外星人移动
        self.alien_move_timer += 1
        if self.alien_move_timer >= max(5, int(40 - self.difficulty * 8)):
            self.alien_move_timer = 0
            move_down = False
            for alien in self.aliens:
                if not alien.alive:
                    continue
                alien.x += self.alien_dir * (self.alien_speed + self.difficulty * 0.3)
                alien.update()
                if alien.x < 20 or alien.x > WIDTH - 50:
                    move_down = True
            if move_down:
                self.alien_dir *= -1
                for alien in self.aliens:
                    alien.y += 20

        # 外星人射击
        self.alien_shoot_timer += 1
        shoot_rate = max(10, int(self.alien_shoot_interval - self.difficulty * 10))
        if self.alien_shoot_timer >= shoot_rate:
            self.alien_shoot_timer = 0
            alive_aliens = [a for a in self.aliens if a.alive]
            if alive_aliens:
                shooter = random.choice(alive_aliens)
                bx = shooter.x + 18
                by = shooter.y + 30
                self.bullets.append(Bullet(bx, by, 5 + self.difficulty * 0.5, (255, 180, 60), 'alien'))

        # 碰撞：玩家子弹 vs 外星人
        for bullet in self.bullets[:]:
            if bullet.owner != 'player':
                continue
            br = pygame.Rect(bullet.x - 3, bullet.y, 6, bullet.height)
            for alien in self.aliens:
                if not alien.alive:
                    continue
                ar = pygame.Rect(alien.x, alien.y, 36, 36)
                if br.colliderect(ar):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    alien.alive = False
                    self.score += alien.score
                    particles.append(Particle(alien.x + 18, alien.y + 18, alien.color, 25))
                    play_sound(hit_sound)
                    # 概率掉落道具
                    if random.random() < 0.08:
                        ptype = random.choices(['rapid', 'spread', 'life'], weights=[4, 3, 2])[0]
                        self.powerups.append(PowerUp(alien.x + 18, alien.y + 18, ptype))
                    break

        # 碰撞：外星人子弹 vs 玩家
        for bullet in self.bullets[:]:
            if bullet.owner != 'alien':
                continue
            br = pygame.Rect(bullet.x - 5, bullet.y - 5, 10, 10)
            pr = pygame.Rect(self.player.x, self.player.y, self.player.width, self.player.height)
            if br.colliderect(pr):
                self.bullets.remove(bullet)
                if self.player.hit():
                    self.screen_shake = 15
                    if self.player.lives <= 0:
                        self.state = 'GAME_OVER'
                        self.transition_timer = 0
                        if self.score > self.high_score:
                            self.high_score = self.score

        # 碰撞：外星人子弹 vs 护盾
        for bullet in self.bullets[:]:
            if bullet.owner != 'alien':
                continue
            for shield in self.shields:
                if shield.hit(bullet.x, bullet.y):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    break

        # 碰撞：玩家子弹 vs 护盾
        for bullet in self.bullets[:]:
            if bullet.owner != 'player':
                continue
            for shield in self.shields:
                if shield.hit(bullet.x, bullet.y - bullet.height // 2):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    break

        # 碰撞：外星人 vs 护盾
        for alien in self.aliens:
            if not alien.alive:
                continue
            ar = pygame.Rect(alien.x, alien.y, 36, 36)
            for shield in self.shields:
                for row in range(5):
                    for col in range(10):
                        if shield.blocks[row][col]:
                            bx = shield.x + col * (shield.width / 10)
                            by = shield.y + row * (shield.height / 5)
                            br = pygame.Rect(bx, by, shield.width / 10, shield.height / 5)
                            if ar.colliderect(br):
                                shield.blocks[row][col] = False

        # 碰撞：外星人 vs 玩家
        for alien in self.aliens:
            if not alien.alive:
                continue
            ar = pygame.Rect(alien.x, alien.y, 36, 36)
            pr = pygame.Rect(self.player.x, self.player.y, self.player.width, self.player.height)
            if ar.colliderect(pr):
                self.player.lives = 0
                self.state = 'GAME_OVER'
                self.transition_timer = 0
                particles.append(Particle(self.player.x + 24, self.player.y + 20, BLUE, 50))
                play_sound(player_die)
                if self.score > self.high_score:
                    self.high_score = self.score

        # 外星人到达底部
        for alien in self.aliens:
            if alien.alive and alien.y > HEIGHT - 120:
                self.player.lives = 0
                self.state = 'GAME_OVER'
                self.transition_timer = 0
                if self.score > self.high_score:
                    self.high_score = self.score
                break

        # 道具更新
        for pu in self.powerups[:]:
            pu.update()
            pr = pygame.Rect(self.player.x, self.player.y, self.player.width, self.player.height)
            pur = pygame.Rect(pu.x - 14, pu.y - 14, 28, 28)
            if pr.colliderect(pur):
                if pu.type == 'rapid':
                    self.player.cooldown_max = max(5, self.player.cooldown_max - 8)
                elif pu.type == 'spread':
                    self.player.power_level = min(3, self.player.power_level + 1)
                elif pu.type == 'life':
                    self.player.lives = min(5, self.player.lives + 1)
                self.powerups.remove(pu)
                particles.append(Particle(pu.x, pu.y, pu.color, 15))
                play_sound(powerup_sound)
            elif pu.off_screen():
                self.powerups.remove(pu)

        # 粒子更新
        for p in particles[:]:
            p.update()
            if not p.alive:
                particles.remove(p)

        # 检查是否消灭了所有外星人
        if all(not a.alive for a in self.aliens):
            self.wave_clear_timer += 1
            if self.wave_clear_timer > 60:
                self.wave_clear_timer = 0
                self.level += 1
                self.difficulty += 0.25
                self.spawn_aliens()
                self.spawn_shields()

        # 自动射击
        keys = pygame.key.get_pressed()
        if keys[pygame.K_SPACE]:
            new_bullets = self.player.shoot()
            self.bullets.extend(new_bullets)

    def draw(self):
        screen.fill(BLACK)
        update_stars()
        draw_stars()

        if self.state == 'START':
            self.draw_start_screen()
            return
        if self.state == 'GAME_OVER':
            self.draw_game_screen()
            return

        # 屏幕震动偏移
        shake_x = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0
        shake_y = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0

        # 临时移动所有渲染坐标（简单的震动实现）
        offset_surface = pygame.Surface((WIDTH, HEIGHT))
        offset_surface.fill(BLACK)
        # 直接用screen画，震动用简单偏移

        # 护盾
        for shield in self.shields:
            shield.draw()

        # 外星人
        for alien in self.aliens:
            alien.draw()

        # 子弹
        for bullet in self.bullets:
            bullet.draw()

        # 道具
        for pu in self.powerups:
            pu.draw()

        # 玩家
        self.player.draw()

        # 粒子
        for p in particles:
            p.draw()

        # 震动偏移
        if self.screen_shake > 0:
            temp = screen.copy()
            screen.fill(BLACK)
            screen.blit(temp, (shake_x, shake_y))

        # UI
        draw_text(f"分数: {self.score}", font_small, WHITE, 10, 10, center=False)
        draw_text(f"最高分: {self.high_score}", font_small, DIM_WHITE, 10, 36, center=False)
        draw_text(f"第 {self.level} 波", font_small, DIM_WHITE, WIDTH - 10, 10, center=False, shadow=False)

        # 生命
        for i in range(self.player.lives):
            lx = WIDTH - 30 - i * 30
            pygame.draw.polygon(screen, CYAN, [
                (lx, HEIGHT - 20), (lx - 7, HEIGHT - 6), (lx + 7, HEIGHT - 6)
            ])

        # 火力等级
        power_labels = {1: '火力 I', 2: '火力 II', 3: '火力 MAX'}
        draw_text(power_labels[self.player.power_level], font_tiny, YELLOW, WIDTH // 2, HEIGHT - 20, center=True, shadow=False)

    def draw_start_screen(self):
        # 标题呼吸效果
        breathe = 1 + math.sin(self.transition_timer * 0.04) * 0.08
        title_size = int(72 * breathe)
        ft = make_font(title_size)
        draw_text("外星人入侵", ft, CYAN, WIDTH // 2, HEIGHT // 3)
        draw_text("SPACE INVADERS", font_medium, DIM_WHITE, WIDTH // 2, HEIGHT // 3 + 60)

        # 闪烁提示
        if self.transition_timer % 60 < 40:
            draw_text("按 ENTER 开始游戏", font_small, WHITE, WIDTH // 2, HEIGHT * 2 // 3)

        draw_text("← → 或 A D 移动", font_tiny, DIM_WHITE, WIDTH // 2, HEIGHT * 2 // 3 + 40, shadow=False)
        draw_text("空格键 射击", font_tiny, DIM_WHITE, WIDTH // 2, HEIGHT * 2 // 3 + 65, shadow=False)
        draw_text("吃掉道具增强火力", font_tiny, DIM_WHITE, WIDTH // 2, HEIGHT * 2 // 3 + 90, shadow=False)

        # 外星人预览
        preview_aliens = [
            Alien(WIDTH // 2 - 90, HEIGHT // 2 - 60, 'top'),
            Alien(WIDTH // 2 - 18, HEIGHT // 2 - 60, 'top'),
            Alien(WIDTH // 2 + 54, HEIGHT // 2 - 60, 'top'),
        ]
        for a in preview_aliens:
            a.draw()

        draw_text("= 30分", font_tiny, WHITE, WIDTH // 2 + 110, HEIGHT // 2 - 42, center=False, shadow=False)
        draw_text("= 20分", font_tiny, WHITE, WIDTH // 2 + 110, HEIGHT // 2 - 15, center=False, shadow=False)
        draw_text("= 10分", font_tiny, WHITE, WIDTH // 2 + 110, HEIGHT // 2 + 12, center=False, shadow=False)

    def draw_game_screen(self):
        # 游戏结束画面
        draw_text("游戏结束", font_large, RED, WIDTH // 2, HEIGHT // 3)
        draw_text(f"最终分数: {self.score}", font_medium, WHITE, WIDTH // 2, HEIGHT // 2 - 20)
        draw_text(f"最高分: {self.high_score}", font_small, YELLOW, WIDTH // 2, HEIGHT // 2 + 30)
        draw_text(f"到达第 {self.level} 波", font_small, DIM_WHITE, WIDTH // 2, HEIGHT // 2 + 60)

        if self.transition_timer % 60 < 40:
            draw_text("按 ENTER 重新开始", font_medium, WHITE, WIDTH // 2, HEIGHT * 2 // 3 + 20)


# ── 主程序 ────────────────────────────────────────────
def main():
    game = Game()
    game.spawn_aliens()
    game.spawn_shields()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    if game.state == 'START':
                        game.start_game()
                    elif game.state == 'GAME_OVER':
                        game.start_game()

        game.update()
        game.draw()
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == '__main__':
    main()
