from settings import * 
from sprites import *
from groups import AllSprites
from support import * 
from timer import Timer
from random import randint
import math

# TODO LIST
# IN PROGRESS - 
# NEXT - 


class Game:
    def __init__(self):
        pygame.init()
        self.display_surface = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption('Platformer')
        self.clock = pygame.time.Clock()
        self.running = True

        # groups 
        self.all_sprites = AllSprites()
        self.collision_sprites = pygame.sprite.Group()
        self.enemy_sprites = pygame.sprite.Group()
        self.load_assets()
        self.setup()
        self.bee_timer = Timer(500, func = self.create_bee, autostart = True, repeat = True)
        self.win = False

    def create_bee(self):
        Bee(frames = self.bee_frames,
            pos = ((WINDOW_WIDTH),(randint(int(self.level_height*0.3),int(self.level_height*0.7)))),
            groups = (self.all_sprites, self.enemy_sprites),
            speed = randint(300,400))

    def create_bullet(self, pos, direction, shooter):
        x = pos[0] + direction * 34 if direction == 1 else pos[0] + direction * 34 - self.bullet_surf.get_width()
        if isinstance(shooter, Boss):
            bullet_surf = self.boss_bullet_surf
            fire_surf = self.boss_fire_surf
            bullet_speed = 750
        else:
            bullet_surf = self.bullet_surf
            fire_surf = self.fire_surf
            bullet_speed = 1000
            
        Bullet(bullet_surf, (x, pos[1]), bullet_speed, direction, (self.all_sprites, shooter.bullet_sprites))
        Fire(fire_surf, pos, self.all_sprites, shooter)
        self.audio['shoot'].play()

    def create_cannonball(self):
        x0, y0 = self.boss.rect.midtop
        xf, yf = self.player.rect.midtop
        g = 50
        vy = -125
        t = ((-vy) + math.sqrt((vy*vy) - (2*g)*(y0 - yf))) / g
        vx = (xf - x0) / t
        direction = pygame.Vector2(vx, vy)
        
        Cannonball(self.cannon_ball_surf, self.boss.rect.midtop, 8, direction, (self.all_sprites, self.boss.bullet_sprites))
        # Fire(pygame.transform.rotate(self.fire_surf, -90), self.boss.rect.midtop, self.all_sprites, self.boss)


    def load_assets(self):
        self.player_frames = import_folder('images', 'player')
        self.bullet_surf = import_image('images', 'gun', 'bullet')
        self.fire_surf = import_image('images', 'gun', 'fire')
        self.boss_bullet_surf = import_image('images', 'gun', 'boss_bullet')
        self.boss_fire_surf = import_image('images', 'gun', 'boss_fire')
        self.bee_frames = import_folder('images', 'enemies', 'bee')
        self.worm_frames = import_folder('images', 'enemies', 'worm')
        self.boss_surf = import_image('images', 'enemies', 'boss')
        self.boss_surf = pygame.transform.smoothscale(self.boss_surf, (128, 128))
        self.cannon_ball_surf = import_image('images', 'gun', 'cannonball')
        self.cannon_ball_surf = pygame.transform.smoothscale(self.cannon_ball_surf, (64, 64))
        self.win_screen = import_image('images', 'screens', 'win')
        self.lose_screen = import_image('images', 'screens', 'game_over')
        self.audio = audio_importer('audio')
        self.adjust_volume(0.3)
        self.audio['music'].play()

    def adjust_volume(self, volume):   
        for audio in self.audio.values():
            audio.set_volume(volume)

    def setup(self):
        tmx_map = load_pygame(join('data', 'maps', 'world.tmx'))
        self.level_width = tmx_map.width * TILE_SIZE
        self.level_height = tmx_map.height * TILE_SIZE

        for x, y, image in tmx_map.get_layer_by_name('Main').tiles():
            Sprite((x * TILE_SIZE,y * TILE_SIZE), image, (self.all_sprites, self.collision_sprites))

        for x, y, image in tmx_map.get_layer_by_name('Decoration').tiles():
            Sprite((x * TILE_SIZE,y * TILE_SIZE), image, (self.all_sprites))
        
        for obj in tmx_map.get_layer_by_name('Entities'):
            if obj.name == 'Player':
                self.player = Player((obj.x, obj.y), self.all_sprites, self.collision_sprites, self.player_frames, self.create_bullet)
            if obj.name == 'Worm':
                Worm(self.worm_frames, pygame.FRect(obj.x, obj.y, obj.width, obj.height), (self.all_sprites, self.enemy_sprites), speed = randint(300,400))
            if obj.name == 'Finish Point':
                self.finish_point = pygame.FRect(obj.x, obj.y, obj.width, obj.height)
            if obj.name == 'Boss_Pos':
                self.boss = Boss((obj.x, obj.y), self.boss_surf, (self.all_sprites, self.enemy_sprites), self.player, self.create_bullet, self.create_cannonball)

    def collision(self):
        for bullet in self.player.bullet_sprites:
            sprite_collision = pygame.sprite.spritecollide(bullet, self.enemy_sprites, False, pygame.sprite.collide_mask)
            if sprite_collision:
                self.audio['impact'].play()
                bullet.kill()
                for sprite in sprite_collision:
                    if isinstance(sprite, Boss):
                        sprite.lives -= 1
                        if sprite.lives <= 0:
                            sprite.destroy()
                    else:
                        sprite.destroy()

        sprite_collision = pygame.sprite.spritecollide(self.player, self.boss.bullet_sprites, True, pygame.sprite.collide_mask)
        if sprite_collision:
            self.audio['impact'].play()
            self.running = False
            for bullet in sprite_collision:
                bullet.kill()
        
        if pygame.sprite.spritecollide(self.player, self.enemy_sprites, False, pygame.sprite.collide_mask):
            self.running = False
        
        if self.player.rect.colliderect(self.finish_point):
            self.win = True
            self.running = False

    def display_final_screen(self):
        if self.win == True:
            screen = self.win_screen
        else:
            screen = self.lose_screen
        
        self.display_surface.blit(screen, (((WINDOW_WIDTH  - screen.width) / 2), ((WINDOW_HEIGHT - screen.height) / 2)))
        pygame.display.update()
        time.sleep(2)

    def run(self):
        while self.running:
            dt = self.clock.tick(FRAMERATE) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
            
            # update
            self.bee_timer.update()
            self.all_sprites.update(dt)
            self.collision()
            if self.player.rect.y >= WINDOW_HEIGHT + self.player.rect.height:
                self.running = False

            # draw 
            self.display_surface.fill(BG_COLOR)
            self.all_sprites.draw(self.player.rect.center)
            pygame.display.update()
        self.display_final_screen()
        pygame.quit()

if __name__ == '__main__':
    game = Game()
    game.run() 