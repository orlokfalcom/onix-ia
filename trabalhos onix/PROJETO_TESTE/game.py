import pgzrun
import random
from pygame import Rect
from pgzero.actor import Actor
from pgzero.keyboard import keys, keyboard
from pgzero import music

# -------------------------------
# 1. CONSTANTES E CONFIGURAÇÕES
# -------------------------------
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 40
HERO_SPEED = 3
ENEMY_SPEED = 2
BULLET_SPEED = 5
SPAWN_INTERVAL = 5.0
TOTAL_PHASES = 5
PHASE_SCORE = [10, 20, 30, 40, 50]

# -------------------------------
# 2. VARIÁVEIS GLOBAIS
# -------------------------------
game_state = "menu"
music_on = False
score = 0
phase = 1
spawn_timer = 0.0
bullets = []
enemies = []

# -------------------------------
# 3. HERÓI
# -------------------------------
heroe = Actor("heroe_idle")
heroe.x = TILE_SIZE * 2
heroe.y = TILE_SIZE * 2
heroe.hp = 10

# -------------------------------
# 4. FUNÇÕES DE LABIRINTO
# -------------------------------
def generate_map():
    map_w = SCREEN_WIDTH // TILE_SIZE
    map_h = SCREEN_HEIGHT // TILE_SIZE
    grid = [[0 for _ in range(map_w)] for _ in range(map_h)]
    for x in range(map_w):
        grid[0][x] = grid[map_h-1][x] = 1
    for y in range(map_h):
        grid[y][0] = grid[y][map_w-1] = 1
    density = phase * 0.15
    for y in range(1, map_h-1):
        for x in range(1, map_w-1):
            if random.random() < density:
                grid[y][x] = 1
    return grid

MAP = generate_map()
MAP_WIDTH = len(MAP[0])
MAP_HEIGHT = len(MAP)

def draw_map():
    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            x_px = x * TILE_SIZE
            y_px = y * TILE_SIZE
            if MAP[y][x] == 1:
                wall = Actor("wall")
                wall.x = x_px
                wall.y = y_px
                wall.draw()
            else:
                floor = Actor("floor")
                floor.x = x_px
                floor.y = y_px
                floor.draw()

# -------------------------------
# 5. CLASSE INIMIGO
# -------------------------------
class Enemy(Actor):
    def __init__(self, x, y, territory):
        super().__init__("enemy_idle")
        self.x = x
        self.y = y
        self.territory = territory
        self.hp = 3

    def move(self):
        dx = random.choice([-ENEMY_SPEED, 0, ENEMY_SPEED])
        dy = random.choice([-ENEMY_SPEED, 0, ENEMY_SPEED])
        new_x = self.x + dx
        new_y = self.y + dy
        if self.territory[0] <= new_x <= self.territory[2] and self.territory[1] <= new_y <= self.territory[3]:
            grid_x = int(new_x // TILE_SIZE)
            grid_y = int(new_y // TILE_SIZE)
            if MAP[grid_y][grid_x] == 0:
                self.x = new_x
                self.y = new_y
                self.update_sprite(dx, dy)
            else:
                self.idle_animation()
        else:
            self.idle_animation()

    def update_sprite(self, dx, dy):
        if dx > 0: self.image = "enemy_right"
        elif dx < 0: self.image = "enemy_left"
        elif dy > 0: self.image = "enemy_down"
        elif dy < 0: self.image = "enemy_up"

    def idle_animation(self):
        self.image = "enemy_idle"

    def shoot(self):
        if random.random() < 0.01:
            dx = heroe.x - self.x
            dy = heroe.y - self.y
            dist = max((dx**2 + dy**2)**0.5, 0.001)
            bullet = Actor("bullet")
            bullet.x = self.x
            bullet.y = self.y
            bullet.owner = "enemy"
            bullet.dx = BULLET_SPEED * dx / dist
            bullet.dy = BULLET_SPEED * dy / dist
            bullets.append(bullet)

# -------------------------------
# 6. SPAWN INIMIGOS
# -------------------------------
def spawn_enemy():
    territory = (TILE_SIZE, TILE_SIZE, SCREEN_WIDTH-TILE_SIZE, SCREEN_HEIGHT-TILE_SIZE)
    while True:
        x = random.randint(territory[0], territory[2])
        y = random.randint(territory[1], territory[3])
        grid_x = int(x // TILE_SIZE)
        grid_y = int(y // TILE_SIZE)
        if MAP[grid_y][grid_x] == 0:
            break
    enemies.append(Enemy(x, y, territory))

# -------------------------------
# 7. UPDATE PRINCIPAL
# -------------------------------
def update(dt):
    global spawn_timer, score, game_state, phase, MAP
    if game_state != "playing":
        return

    dx, dy = 0, 0
    if keyboard.left: dx = -HERO_SPEED; heroe.image="heroe_left"
    elif keyboard.right: dx = HERO_SPEED; heroe.image="heroe_right"
    elif keyboard.up: dy = -HERO_SPEED; heroe.image="heroe_up"
    elif keyboard.down: dy = HERO_SPEED; heroe.image="heroe_down"
    else: heroe.image="heroe_idle"

    new_x = heroe.x + dx
    new_y = heroe.y + dy
    grid_x = int(new_x // TILE_SIZE)
    grid_y = int(new_y // TILE_SIZE)
    if MAP[grid_y][grid_x]==0: heroe.x=new_x; heroe.y=new_y

    spawn_timer += dt
    if spawn_timer >= SPAWN_INTERVAL:
        spawn_timer = 0
        spawn_enemy()

    for enemy in enemies[:]:
        enemy.move()
        enemy.shoot()

    for bullet in bullets[:]:
        next_x = bullet.x + getattr(bullet, "dx", 0)
        next_y = bullet.y + getattr(bullet, "dy", 0)
        grid_x = int(next_x // TILE_SIZE)
        grid_y = int(next_y // TILE_SIZE)
        if MAP[grid_y][grid_x]==1:
            bullets.remove(bullet)
            continue
        bullet.x = next_x
        bullet.y = next_y

        if hasattr(bullet,"owner") and bullet.owner=="enemy":
            if bullet.colliderect(heroe):
                heroe.hp-=1
                bullets.remove(bullet)
                if heroe.hp<=0: game_state="game_over"

        if hasattr(bullet,"owner") and bullet.owner=="hero":
            for enemy in enemies[:]:
                if bullet.colliderect(enemy):
                    enemy.hp-=1
                    bullets.remove(bullet)
                    if enemy.hp<=0:
                        enemies.remove(enemy)
                        score+=1
                    break

    if score>=PHASE_SCORE[phase-1]:
        if phase<TOTAL_PHASES:
            phase+=1
            start_game()
        else:
            game_state="victory"

# -------------------------------
# 8. DRAW PRINCIPAL
# -------------------------------
def draw():
    screen.clear()
    if game_state=="menu": draw_menu()
    elif game_state=="playing":
        draw_map()
        heroe.draw()
        for enemy in enemies: enemy.draw()
        for bullet in bullets: bullet.draw()
        screen.draw.text(f"HP: {heroe.hp} Score: {score} Phase: {phase}",(10,10),color="white")
    elif game_state=="game_over":
        screen.draw.text("GAME OVER", center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2), fontsize=50, color="red")
        screen.draw.text("Click to return to menu", center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2+50), fontsize=30, color="white")
    elif game_state=="victory":
        screen.draw.text("YOU WIN!", center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2), fontsize=50, color="yellow")
        screen.draw.text("Click to return to menu", center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2+50), fontsize=30, color="white")

# -------------------------------
# 9. MENU
# -------------------------------
menu_buttons = [
    {"text":"Start Game","rect":Rect(300,180,200,60),"action":"start"},
    {"text":"Toggle Music","rect":Rect(300,280,200,60),"action":"music"},
    {"text":"Exit","rect":Rect(300,380,200,60),"action":"exit"}
]

def draw_menu():
    screen.fill("black")
    for btn in menu_buttons:
        screen.draw.filled_rect(btn["rect"],"gray")
        screen.draw.text(btn["text"],center=btn["rect"].center,color="white",fontsize=30)

def on_mouse_down(pos):
    global game_state, music_on
    if game_state=="menu":
        for btn in menu_buttons:
            if btn["rect"].collidepoint(pos):
                if btn["action"]=="start": start_game()
                elif btn["action"]=="music":
                    music_on = not music_on
                    if music_on: music.play("background")
                    else: music.stop()
                elif btn["action"]=="exit": exit()
    elif game_state in ["game_over","victory"]:
        game_state="menu"

# -------------------------------
# 10. START GAME
# -------------------------------
def start_game():
    global game_state, heroe, enemies, bullets, score, spawn_timer, MAP
    game_state="playing"
    heroe.hp=10
    heroe.x=TILE_SIZE*2
    heroe.y=TILE_SIZE*2
    enemies.clear()
    bullets.clear()
    score=0
    spawn_timer=0.0
    MAP=generate_map()

# -------------------------------
# 11. TIROS HERÓI
# -------------------------------
def on_key_down(key):
    if key==keys.SPACE and game_state=="playing" and enemies:
        target=min(enemies, key=lambda e:((e.x-heroe.x)**2+(e.y-heroe.y)**2))
        dx=target.x-heroe.x
        dy=target.y-heroe.y
        dist=max((dx**2+dy**2)**0.5,0.001)
        bullet=Actor("bullet")
        bullet.x=heroe.x
        bullet.y=heroe.y
        bullet.owner="hero"
        bullet.dx=BULLET_SPEED*dx/dist
        bullet.dy=BULLET_SPEED*dy/dist
        bullets.append(bullet)

# -------------------------------
# 12. RODAR JOGO
# -------------------------------
pgzrun.go()
