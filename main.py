import pygame
import sys
import random

# 初期設定
pygame.init()
WIDTH, HEIGHT = 520, 640
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Depth Runner")
CLOCK = pygame.time.Clock()
FPS = 60

# 色
BG_TOP = (4, 8, 32)
BG_BOTTOM = (18, 55, 120)
ROAD_COLOR = (18, 22, 36)
ROAD_EDGE = (130, 150, 190)
ROAD_CENTER_LINE = (220, 230, 250)
PLAYER_MAIN = (215, 235, 255)
PLAYER_SHADOW = (15, 20, 35)
COIN_COLOR = (250, 220, 80)
COIN_HIGHLIGHT = (255, 250, 210)
WALL_MAIN = (225, 95, 95)
WALL_DARK = (160, 50, 50)
JUMP_OBSTACLE_MAIN = (90, 200, 230)
JUMP_OBSTACLE_DARK = (40, 130, 170)
BULLET_COLOR = (255, 252, 230)
BULLET_TRAIL = (200, 210, 255)
TEXT_COLOR = (255, 255, 255)

# フォント（少し小さめ）
font_small = pygame.font.SysFont(None, 26)
font_large = pygame.font.SysFont(None, 48)

# 背景の星
STARS = [
    (random.randint(0, WIDTH - 1), random.randint(0, HEIGHT // 2))
    for _ in range(40)
]

# 道の設定
ROAD_NEAR_Y = HEIGHT - 110
ROAD_FAR_Y = HEIGHT // 7
ROAD_HALF_WIDTH_NEAR = 180
ROAD_HALF_WIDTH_FAR = 60

# プレイヤー・ゲーム設定
PLAYER_MAX_HP = 2
PLAYER_JUMP_TIME = 0.45
PLAYER_JUMP_HEIGHT = 50
PLAYER_MOVE_SPEED = 1.6
TIME_LIMIT = 30.0

# 弾
MAX_SHOTS = 10
BULLET_SPEED = 1.5

# 状態
player_x = 0.0
player_hp = PLAYER_MAX_HP
score = 0
game_over = False
time_left = TIME_LIMIT
is_jumping = False
jump_timer = 0.0

objects = []  # coin / wall / jump
coin_spawn_timer = 0.0
wall_spawn_timer = 0.0
jump_spawn_timer = 0.0

bullets = []
ammo_left = MAX_SHOTS

# 流れ・出現間隔
SPEED = 0.8
SPAWN_INTERVAL_COINS = 0.5
SPAWN_INTERVAL_WALLS = 0.9
SPAWN_INTERVAL_JUMP = 2.0

# 当たり判定
HIT_DEPTH = 0.08
HIT_X_RANGE = 0.18
JUMP_HIT_DEPTH_RANGE = 0.1


def draw_background():
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(BG_TOP[0] * (1 - t) + BG_BOTTOM[0] * t)
        g = int(BG_TOP[1] * (1 - t) + BG_BOTTOM[1] * t)
        b = int(BG_TOP[2] * (1 - t) + BG_BOTTOM[2] * t)
        pygame.draw.line(SCREEN, (r, g, b), (0, y), (WIDTH, y))
    for x, y in STARS:
        pygame.draw.circle(SCREEN, (240, 245, 255), (x, y), 1)


def road_half_width_at_depth(depth: float) -> float:
    return ROAD_HALF_WIDTH_FAR + (ROAD_HALF_WIDTH_NEAR - ROAD_HALF_WIDTH_FAR) * (1.0 - depth)


def world_to_screen_x(x_norm: float, depth: float) -> float:
    half_w = road_half_width_at_depth(depth)
    return WIDTH // 2 + x_norm * half_w


def y_at_depth(depth: float) -> float:
    return ROAD_NEAR_Y - (ROAD_NEAR_Y - ROAD_FAR_Y) * depth


def size_scale_at_depth(depth: float) -> float:
    return 1.0 - 0.7 * depth


def draw_road():
    near_half = ROAD_HALF_WIDTH_NEAR * 1.1
    far_half = ROAD_HALF_WIDTH_FAR * 1.1

    near_left = WIDTH // 2 - near_half
    near_right = WIDTH // 2 + near_half
    far_left = WIDTH // 2 - far_half
    far_right = WIDTH // 2 + far_half

    pygame.draw.polygon(
        SCREEN,
        ROAD_COLOR,
        [
            (near_left, ROAD_NEAR_Y + 60),
            (near_right, ROAD_NEAR_Y + 60),
            (far_right, ROAD_FAR_Y - 40),
            (far_left, ROAD_FAR_Y - 40),
        ],
    )

    highlight_color = (
        min(ROAD_COLOR[0] + 20, 255),
        min(ROAD_COLOR[1] + 20, 255),
        min(ROAD_COLOR[2] + 20, 255),
    )
    pygame.draw.polygon(
        SCREEN,
        highlight_color,
        [
            (near_left + 40, ROAD_NEAR_Y + 50),
            (near_right - 40, ROAD_NEAR_Y + 50),
            (far_right - 10, ROAD_FAR_Y - 40),
            (far_left + 10, ROAD_FAR_Y - 40),
        ],
    )

    for i in range(12):
        d1 = i / 12.0
        d2 = (i + 0.6) / 12.0
        y1 = y_at_depth(d1)
        y2 = y_at_depth(d2)
        x1 = world_to_screen_x(0.0, d1)
        x2 = world_to_screen_x(0.0, d2)
        pygame.draw.line(SCREEN, ROAD_CENTER_LINE, (x1, y1), (x2, y2), 3)

    pygame.draw.lines(
        SCREEN,
        ROAD_EDGE,
        True,
        [
            (near_left, ROAD_NEAR_Y + 60),
            (near_right, ROAD_NEAR_Y + 60),
            (far_right, ROAD_FAR_Y - 40),
            (far_left, ROAD_FAR_Y - 40),
        ],
        3,
    )


def draw_player():
    base_y = ROAD_NEAR_Y + 20
    x_screen = world_to_screen_x(player_x, 0.0)

    jump_offset = 0
    if is_jumping:
        t = jump_timer / PLAYER_JUMP_TIME
        if t > 1.0:
            t = 1.0
        jump_offset = -PLAYER_JUMP_HEIGHT * (1 - (2 * t - 1) ** 2)

    shadow_width = 46
    shadow_height = 12
    shadow_rect = pygame.Rect(0, 0, shadow_width, shadow_height)
    shadow_rect.centerx = int(x_screen)
    shadow_rect.centery = int(base_y + 8)
    pygame.draw.ellipse(SCREEN, PLAYER_SHADOW, shadow_rect)

    body_width = 36
    body_height = 56
    body_rect = pygame.Rect(0, 0, body_width, body_height)
    body_rect.centerx = int(x_screen)
    body_rect.bottom = int(base_y + jump_offset)
    pygame.draw.rect(SCREEN, PLAYER_MAIN, body_rect, border_radius=10)

    head_radius = 16
    head_center = (int(x_screen), int(body_rect.top - head_radius + 6))
    pygame.draw.circle(SCREEN, PLAYER_MAIN, head_center, head_radius)

    pygame.draw.line(
        SCREEN,
        (200, 210, 240),
        (body_rect.centerx, body_rect.top + 8),
        (body_rect.centerx, body_rect.bottom - 10),
        2,
    )


def draw_objects():
    for obj in objects:
        depth = obj["depth"]
        x_norm = obj["x"]
        obj_type = obj["type"]

        cx = world_to_screen_x(x_norm, depth)
        cy = y_at_depth(depth)
        scale = size_scale_at_depth(depth)

        if obj_type == "coin":
            radius = int(14 * scale)
            pygame.draw.circle(SCREEN, COIN_COLOR, (int(cx), int(cy)), radius)
            pygame.draw.circle(SCREEN, (230, 200, 50), (int(cx), int(cy)), radius, 2)
            highlight_r = max(radius // 2, 4)
            pygame.draw.circle(
                SCREEN,
                COIN_HIGHLIGHT,
                (int(cx - radius * 0.3), int(cy - radius * 0.3)),
                highlight_r,
            )

        elif obj_type == "wall":
            w = int(60 * scale)
            h = int(80 * scale)
            rect = pygame.Rect(0, 0, w, h)
            rect.centerx = int(cx)
            rect.bottom = int(cy + h // 2)
            pygame.draw.rect(SCREEN, WALL_MAIN, rect, border_radius=5)
            side_rect = pygame.Rect(rect.right - w // 4, rect.top, w // 4, h)
            pygame.draw.rect(SCREEN, WALL_DARK, side_rect, border_radius=3)
            pygame.draw.rect(SCREEN, WALL_DARK, rect, 2, border_radius=5)

        elif obj_type == "jump":
            bar_half = road_half_width_at_depth(depth) * 0.95
            bar_height = int(16 * scale)
            y_bar = cy + int(10 * scale)

            main_rect = pygame.Rect(0, 0, int(bar_half * 2), bar_height)
            main_rect.centerx = WIDTH // 2
            main_rect.centery = int(y_bar)

            pygame.draw.rect(SCREEN, JUMP_OBSTACLE_MAIN, main_rect, border_radius=6)
            pygame.draw.rect(SCREEN, JUMP_OBSTACLE_DARK, main_rect, 2, border_radius=6)


def draw_bullets():
    for b in bullets:
        depth = b["depth"]
        x_norm = b["x"]

        cx = world_to_screen_x(x_norm, depth)
        cy = y_at_depth(depth)
        scale = size_scale_at_depth(depth)

        length = int(40 * scale)
        width = max(int(4 * scale), 2)

        pygame.draw.line(
            SCREEN,
            BULLET_TRAIL,
            (int(cx), int(cy + length * 0.4)),
            (int(cx), int(cy + length)),
            width,
        )
        pygame.draw.circle(SCREEN, BULLET_COLOR, (int(cx), int(cy)), max(width + 1, 3))


def draw_ui():
    score_text = font_small.render(f"Score: {score}", True, TEXT_COLOR)
    hp_text = font_small.render(f"HP: {player_hp}", True, TEXT_COLOR)
    time_text = font_small.render(f"Time: {int(time_left):2d}s", True, TEXT_COLOR)
    ammo_text = font_small.render(f"Shot: {ammo_left}", True, TEXT_COLOR)

    SCREEN.blit(score_text, (18, 14))
    SCREEN.blit(hp_text, (18, 40))
    SCREEN.blit(time_text, (18, 66))
    SCREEN.blit(ammo_text, (18, 92))

    if game_over:
        over_text = font_large.render("GAME OVER", True, TEXT_COLOR)
        info_text = font_small.render("Press R to restart", True, TEXT_COLOR)
        rect1 = over_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 24))
        rect2 = info_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 16))
        SCREEN.blit(over_text, rect1)
        SCREEN.blit(info_text, rect2)


def reset_game():
    global player_x, player_hp, score, game_over, time_left
    global is_jumping, jump_timer
    global objects, coin_spawn_timer, wall_spawn_timer, jump_spawn_timer
    global bullets, ammo_left

    player_x = 0.0
    player_hp = PLAYER_MAX_HP
    score = 0
    game_over = False
    time_left = TIME_LIMIT
    is_jumping = False
    jump_timer = 0.0

    objects = []
    coin_spawn_timer = 0.0
    wall_spawn_timer = 0.0
    jump_spawn_timer = 0.0

    bullets = []
    ammo_left = MAX_SHOTS


def main():
    global player_x, player_hp, score, game_over, time_left
    global is_jumping, jump_timer
    global objects, coin_spawn_timer, wall_spawn_timer, jump_spawn_timer
    global bullets, ammo_left

    reset_game()
    running = True

    while running:
        dt = CLOCK.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if not game_over:
                    if event.key == pygame.K_SPACE and not is_jumping:
                        is_jumping = True
                        jump_timer = 0.0
                    elif event.key == pygame.K_x and ammo_left > 0:
                        bullets.append({"x": player_x, "depth": 0.02})
                        ammo_left -= 1
                else:
                    if event.key == pygame.K_r:
                        reset_game()

        keys = pygame.key.get_pressed()

        if not game_over:
            # 移動
            if keys[pygame.K_LEFT]:
                player_x -= PLAYER_MOVE_SPEED * dt
            if keys[pygame.K_RIGHT]:
                player_x += PLAYER_MOVE_SPEED * dt
            player_x = max(-1.0, min(1.0, player_x))

            # 時間
            time_left -= dt
            if time_left <= 0:
                time_left = 0
                game_over = True

            # ジャンプ
            if is_jumping:
                jump_timer += dt
                if jump_timer >= PLAYER_JUMP_TIME:
                    is_jumping = False
                    jump_timer = 0.0

            # 出現タイマー
            coin_spawn_timer += dt
            wall_spawn_timer += dt
            jump_spawn_timer += dt

            if coin_spawn_timer >= SPAWN_INTERVAL_COINS:
                coin_spawn_timer -= SPAWN_INTERVAL_COINS
                x = random.uniform(-1.0, 1.0)
                objects.append({"type": "coin", "x": x, "depth": 1.0})

            if wall_spawn_timer >= SPAWN_INTERVAL_WALLS:
                wall_spawn_timer -= SPAWN_INTERVAL_WALLS
                x = random.uniform(-1.0, 1.0)
                objects.append({"type": "wall", "x": x, "depth": 1.0})

            if jump_spawn_timer >= SPAWN_INTERVAL_JUMP:
                jump_spawn_timer -= SPAWN_INTERVAL_JUMP
                objects.append({"type": "jump", "x": 0.0, "depth": 1.0, "hit": False})

            # 奥 → 手前
            for obj in objects:
                obj["depth"] -= SPEED * dt

            for b in bullets:
                b["depth"] += BULLET_SPEED * dt

            # 弾と壁
            destroyed_walls = set()
            used_bullets = set()
            for i, obj in enumerate(objects):
                if obj["type"] != "wall":
                    continue
                for j, b in enumerate(bullets):
                    if abs(b["x"] - obj["x"]) <= HIT_X_RANGE and abs(b["depth"] - obj["depth"]) <= 0.06:
                        destroyed_walls.add(i)
                        used_bullets.add(j)
                        break

            # 壊した壁のぶんスコア
            score += len(destroyed_walls)

            # オブジェクトとプレイヤー
            new_objects = []
            for i, obj in enumerate(objects):
                if i in destroyed_walls:
                    continue

                depth = obj["depth"]
                obj_type = obj["type"]

                if depth < -0.1:
                    continue

                if obj_type in ("coin", "wall"):
                    if abs(obj["x"] - player_x) <= HIT_X_RANGE and -0.02 <= depth <= HIT_DEPTH:
                        if obj_type == "coin":
                            score += 1
                        else:
                            if not is_jumping:
                                player_hp -= 1
                        continue

                if obj_type == "jump":
                    if -0.02 <= depth <= JUMP_HIT_DEPTH_RANGE:
                        if not is_jumping and not obj.get("hit", False):
                            player_hp -= 1
                            obj["hit"] = True

                new_objects.append(obj)

            objects = new_objects

            # 弾の整理
            new_bullets = []
            for j, b in enumerate(bullets):
                if j in used_bullets:
                    continue
                if b["depth"] > 1.2:
                    continue
                new_bullets.append(b)
            bullets = new_bullets

            if player_hp <= 0:
                game_over = True

        # 描画
        draw_background()
        draw_road()
        draw_objects()
        draw_bullets()
        draw_player()
        draw_ui()

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
