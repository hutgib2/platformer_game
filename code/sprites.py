from settings import *
from timer import Timer
from math import sin
from random import randint

class Sprite(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_frect(topleft = pos)

class Bullet(Sprite):
    def __init__(self, surf, pos, speed, direction, groups):
        super().__init__(pos, surf, groups)
        self.image = pygame.transform.flip(self.image, direction == -1, False)
        self.direction = direction
        self.speed = speed
    def update(self, dt):
        self.rect.x += self.direction * self.speed * dt
        if self.rect.x >= WINDOW_WIDTH or self.rect.x <= 0:
            self.kill()

class Cannonball(Sprite):
    def __init__(self, surf, pos, speed, direction, groups):
        super().__init__(pos, surf, groups)
        self.direction = direction
        self.gravity = 50
        self.speed = speed

    def update(self, dt):
        self.direction.y += self.gravity * self.speed * dt
        self.rect.x += self.direction.x * self.speed * dt
        self.rect.y += self.direction.y * self.speed * dt
        if self.rect.y > WINDOW_HEIGHT:
            self.kill()

class Fire(Sprite):
    def __init__(self, surf, pos, groups, shooter):
        super().__init__(pos, surf, groups)
        self.shooter = shooter
        self.flip = shooter.flip
        self.timer = Timer(75, autostart = True, func = self.kill)
        self.y_offset = pygame.Vector2(0, 8)
        if self.shooter.flip:
            self.rect.midright = self.shooter.rect.midleft + self.y_offset
            self.image = pygame.transform.flip(self.image, True, False)
        else:
            self.rect.midleft = self.shooter.rect.midright + self.y_offset

    def update(self, _):
        self.timer.update()

        if self.shooter.flip:
            self.rect.midright = self.shooter.rect.midleft + self.y_offset
        else:
            self.rect.midleft = self.shooter.rect.midright + self.y_offset
        
        if self.flip != self.shooter.flip:
            self.kill()


class AnimatedSprite(Sprite):
    def __init__(self, frames, pos, groups):
        self.frames, self.frame_index, self.animation_speed = frames, 0, 10
        super().__init__(pos, self.frames[self.frame_index], groups)

    def animate(self, dt):
        self.frame_index += self.animation_speed * dt
        self.image = self.frames[int(self.frame_index) % len(self.frames)]

class Boss(Sprite):
    def __init__(self, pos, surf, groups, player, create_bullet, create_cannonball):
        super().__init__(pos, surf, groups)
        self.create_bullet = create_bullet
        self.death_timer = Timer(200, func = self.kill)
        self.gun_timer = Timer(1000, lambda: create_bullet(self.rect.center, -1, self), repeat=True, autostart=True)
        self.cannon_timer = Timer(3000, create_cannonball, repeat=True, autostart=True)
        self.lives = 5
        self.bullet_sprites = pygame.sprite.Group()
        self.player = player
        self.flip = True

    def destroy(self):
        self.death_timer.activate()
        self.image = pygame.mask.from_surface(self.image).to_surface()
        self.image.set_colorkey('black')

    def update(self, _):
        self.gun_timer.update()
        self.cannon_timer.update()
        self.death_timer.update()
        pass

class Player(AnimatedSprite):
    def __init__(self, pos, groups, collision_sprites, frames, create_bullet):
        super().__init__(frames, pos, groups)
        self.flip = False
        self.create_bullet = create_bullet
        self.direction = pygame.Vector2()
        self.collision_sprites = collision_sprites
        self.speed = 400
        self.gravity = 50
        self.bullet_sprites = pygame.sprite.Group()
        self.on_floor = False
        self.shoot_timer = Timer(250)

    def update(self, dt):
        self.shoot_timer.update()
        self.check_floor()
        self.input()
        self.move(dt)
        self.animate(dt)

    def input(self):
        keys = pygame.key.get_pressed()
        self.direction.x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        if keys[pygame.K_w] and self.on_floor == True:
            self.direction.y = -20
        if keys[pygame.K_s] and not self.shoot_timer:
            self.create_bullet(self.rect.center, -1 if self.flip else 1, self)
            self.shoot_timer.activate()

    def move(self, dt):
        self.rect.x += self.direction.x * self.speed * dt
        self.collision('horizontal')
        self.direction.y += self.gravity * dt
        self.rect.y += self.direction.y
        self.collision('vertical')

    def animate(self, dt):
        if self.direction.x:
            self.frame_index += self.animation_speed * dt
            self.flip = self.direction.x < 0
        else: self.frame_index = 0
        if not self.on_floor:   
            self.frame_index = 1

        self.image = self.frames[int(self.frame_index) % len(self.frames)]
        self.image = pygame.transform.flip(self.image, self.flip, False)

    def collision(self, direction):
        for sprite in self.collision_sprites:
            if sprite.rect.colliderect(self.rect):
                if direction == 'horizontal':
                    if self.direction.x > 0: self.rect.right = sprite.rect.left
                    if self.direction.x < 0: self.rect.left = sprite.rect.right
                if direction == 'vertical':
                    if self.direction.y > 0: self.rect.bottom = sprite.rect.top
                    if self.direction.y < 0: self.rect.top = sprite.rect.bottom
                    self.direction.y = 0


    def check_floor(self):
        bottom_rect = pygame.FRect((0,0), (self.rect.width, 2)).move_to(midtop = self.rect.midbottom)
        if bottom_rect.collidelist([sprite.rect for sprite in self.collision_sprites]) >= 0:
            self.on_floor = True 
        else:
            self.on_floor = False

class Enemy(AnimatedSprite):
    def __init__(self, frames, pos, groups, speed):
        super().__init__(frames, pos, groups)
        self.death_timer = Timer(200, func = self.kill)
        self.allgroup, self.enemygroup = groups

    def destroy(self):
        self.remove(self.enemygroup)
        self.death_timer.activate()
        self.animation_speed = 0
        self.image = pygame.mask.from_surface(self.image).to_surface()
        self.image.set_colorkey('black')

    def update(self, dt):
        self.death_timer.update()
        if not self.death_timer:
            self.move(dt)
            self.animate(dt)
        self.constraint()

class Bee(Enemy):
    def __init__(self, frames, pos, groups, speed):
        super().__init__(frames, pos, groups, speed)
        self.speed = speed
        self.amplitude = randint(300,400)
        self.frequency = randint(400,600)

    def move(self, dt):
        self.rect.x -= self.speed * dt
        self.rect.y += sin(pygame.time.get_ticks() / self.frequency) * self.amplitude * dt

    def constraint(self):
        if self.rect.right <= 0:
            self.kill()

class Worm(Enemy):
    def __init__(self, frames, rect, groups, speed):
        super().__init__(frames, rect.topleft, groups, speed)
        self.rect.bottomleft = rect.bottomleft
        self.hitbox_rect = rect
        self.speed = randint(160,200)
        self.direction = 1

    def move(self, dt):
        self.rect.x += self.direction * self.speed * dt

    def constraint(self):
        if not self.hitbox_rect.contains(self.rect):
            self.direction *= -1
            self.frames = [pygame.transform.flip(surf, True, False) for surf in self.frames]

    def check_floor(self):
        pass