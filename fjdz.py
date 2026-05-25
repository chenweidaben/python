import pygame
import random
import sys

# 初始化 pygame
pygame.init()

# 屏幕尺寸
WIDTH, HEIGHT = 480, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("飞机大战")

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)

# 帧率
clock = pygame.time.Clock()
FPS = 60

# 玩家属性
player_width, player_height = 50, 60
player_x = WIDTH // 2 - player_width // 2
player_y = HEIGHT - player_height - 20
player_speed = 8

# 子弹列表
bullets = []
bullet_speed = -10
bullet_width, bullet_height = 5, 15

# 敌机列表
enemies = []
enemy_width, enemy_height = 50, 40
enemy_speed = 5
# 敌机生成计时器
enemy_timer = 0
enemy_interval = 40  # 帧数间隔

# 分数
score = 0
font = pygame.font.Font(None, 36)

# 游戏状态
running = True
game_over = False


def draw_player(x, y):
    """绘制玩家飞机（简单三角形）"""
    # 机身 (矩形)
    pygame.draw.rect(screen, BLUE, (x + player_width//2 - 10, y, 20, player_height))
    # 机翼 (三角形)
    pygame.draw.polygon(screen, BLUE, [(x, y + 20), (x + player_width//2, y), (x + player_width, y + 20)])
    # 尾翼
    pygame.draw.polygon(screen, BLUE, [(x + 5, y + player_height - 10), (x + player_width - 5, y + player_height - 10), (x + player_width//2, y + player_height)])


def draw_bullet(x, y):
    """绘制子弹"""
    pygame.draw.rect(screen, GREEN, (x, y, bullet_width, bullet_height))


def draw_enemy(x, y):
    """绘制敌机（红色倒三角）"""
    pygame.draw.polygon(screen, RED, [(x, y + enemy_height), (x + enemy_width//2, y), (x + enemy_width, y + enemy_height)])
    pygame.draw.rect(screen, RED, (x + enemy_width//2 - 10, y + 5, 20, enemy_height - 10))


def show_score(score):
    """显示分数"""
    text = font.render(f"分数: {score}", True, WHITE)
    screen.blit(text, (10, 10))


def show_game_over():
    """显示游戏结束文字"""
    text1 = font.render("游戏结束", True, WHITE)
    text2 = font.render("按 R 重新开始", True, WHITE)
    text_rect1 = text1.get_rect(center=(WIDTH//2, HEIGHT//2 - 30))
    text_rect2 = text2.get_rect(center=(WIDTH//2, HEIGHT//2 + 10))
    screen.blit(text1, text_rect1)
    screen.blit(text2, text_rect2)


def reset_game():
    """重置游戏状态"""
    global player_x, bullets, enemies, score, game_over, enemy_timer
    player_x = WIDTH // 2 - player_width // 2
    bullets.clear()
    enemies.clear()
    score = 0
    game_over = False
    enemy_timer = 0


# 主循环
while running:
    screen.fill(BLACK)

    # 事件处理
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if game_over:
                if event.key == pygame.K_r:
                    reset_game()
            else:
                if event.key == pygame.K_SPACE:
                    # 发射子弹，从玩家顶部中间射出
                    bullet_x = player_x + player_width//2 - bullet_width//2
                    bullet_y = player_y
                    bullets.append([bullet_x, bullet_y])

    if not game_over:
        # 键盘持续按压检测
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and player_x > 0:
            player_x -= player_speed
        if keys[pygame.K_RIGHT] and player_x < WIDTH - player_width:
            player_x += player_speed

        # 更新子弹位置
        for bullet in bullets[:]:
            bullet[1] += bullet_speed
            if bullet[1] < -bullet_height:
                bullets.remove(bullet)

        # 生成敌机
        enemy_timer += 1
        if enemy_timer >= enemy_interval:
            enemy_timer = 0
            enemy_x = random.randint(0, WIDTH - enemy_width)
            enemy_y = -enemy_height
            enemies.append([enemy_x, enemy_y])

        # 更新敌机位置
        for enemy in enemies[:]:
            enemy[1] += enemy_speed
            if enemy[1] > HEIGHT:
                enemies.remove(enemy)

        # 碰撞检测：子弹 vs 敌机
        for bullet in bullets[:]:
            bullet_rect = pygame.Rect(bullet[0], bullet[1], bullet_width, bullet_height)
            for enemy in enemies[:]:
                enemy_rect = pygame.Rect(enemy[0], enemy[1], enemy_width, enemy_height)
                if bullet_rect.colliderect(enemy_rect):
                    if bullet in bullets and enemy in enemies:
                        bullets.remove(bullet)
                        enemies.remove(enemy)
                        score += 10
                    break  # 一颗子弹只消灭一个敌机

        # 碰撞检测：玩家 vs 敌机
        player_rect = pygame.Rect(player_x, player_y, player_width, player_height)
        for enemy in enemies:
            enemy_rect = pygame.Rect(enemy[0], enemy[1], enemy_width, enemy_height)
            if player_rect.colliderect(enemy_rect):
                game_over = True
                break

        # 绘制所有元素
        draw_player(player_x, player_y)
        for bullet in bullets:
            draw_bullet(bullet[0], bullet[1])
        for enemy in enemies:
            draw_enemy(enemy[0], enemy[1])
        show_score(score)
    else:
        # 游戏结束画面
        draw_player(player_x, player_y)
        for bullet in bullets:
            draw_bullet(bullet[0], bullet[1])
        for enemy in enemies:
            draw_enemy(enemy[0], enemy[1])
        show_score(score)
        show_game_over()

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()