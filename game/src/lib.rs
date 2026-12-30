//! The whole game simulation. JavaScript passes in input and frame time, and
//! draws the list of sprites this module writes. Nothing allocates during play,
//! so there are no garbage-collection hitches.

use std::ptr::addr_of_mut;

/// Everyone plays on the same size field, so scores are comparable across devices.
const W: f32 = 360.0;
const H: f32 = 640.0;

const MAX_BULLETS: usize = 2048;
const MAX_PARTICLES: usize = 256;
const MAX_SPRITES: usize = MAX_BULLETS + MAX_PARTICLES + 40;
const FLOATS: usize = 7;

const WAVE_SECONDS: f32 = 20.0;
/// A short breather at the start of each wave.
const WAVE_LULL: f32 = 1.4;
const PLANE_SPEED: f32 = 1100.0;
/// The sideways speed at which the plane banks all the way over.
const BANK_SPEED: f32 = 265.0;
/// Much smaller than the plane, so near misses feel like near misses.
const PLAYER_RADIUS: f32 = 4.0;
/// Bullets never appear closer to the player than this.
const SAFE_SPAWN: f32 = 130.0;

// Sprite numbers. These must match the order in sprites.js.
const PLANE: f32 = 0.0;
const SHADOW: f32 = 1.0;
const PROP: f32 = 2.0;
const ORB_PINK: f32 = 3.0;
const ORB_ORANGE: f32 = 4.0;
const DART: f32 = 5.0;
const SMOKE: f32 = 6.0;
const FIRE: f32 = 7.0;
const RING: f32 = 8.0;
const CORE: f32 = 9.0;
const BOMB: f32 = 10.0;
const MINI: f32 = 11.0;

/// Every wave is a new place, in a different order each game. Must match the list in places.js.
const PLACES: usize = 56;
const CROSSFADE_SECONDS: f32 = 1.2;
/// The background pictures repeat after this many units. Must match render.js.
const SCROLL_LOOP: f32 = 1080.0;

/// How long a bomb swells before it bursts, and how big it gets.
const FUSE: f32 = 2.4;
const BOMB_RADIUS: f32 = 16.0;
/// A bomb waits to burst until it's at least this far from the player.
const BURST_ROOM: f32 = 95.0;

const EV_DIED: u32 = 1;
const EV_WAVE: u32 = 2;

#[derive(Clone, Copy, PartialEq)]
enum Mode {
    Menu,
    Play,
    Dead,
}

#[derive(Clone, Copy)]
struct Bullet {
    x: f32,
    y: f32,
    vx: f32,
    vy: f32,
    rot: f32,
    kind: f32,
    radius: f32,
    /// Seconds until a bomb bursts. Zero for everything else.
    fuse: f32,
}

#[derive(Clone, Copy)]
struct Particle {
    x: f32,
    y: f32,
    vx: f32,
    vy: f32,
    age: f32,
    life: f32,
    size: f32,
    kind: f32,
}

struct Game {
    rng: u32,
    mode: Mode,
    clock: f32,
    time: f32,
    dead_for: f32,
    wave: u32,
    events: u32,
    px: f32,
    py: f32,
    bank: f32,
    tx: f32,
    ty: f32,
    rain: f32,
    next_pattern: f32,
    scroll: f32,
    shake: f32,
    bullets: [Bullet; MAX_BULLETS],
    n_bullets: usize,
    particles: [Particle; MAX_PARTICLES],
    n_particles: usize,
    order: [usize; PLACES],
    place: usize,
    old_place: usize,
    /// How far the new place has faded in, from 0 to 1.
    mix: f32,
    next_bomb: f32,
    scene: [f32; 6],
    out: [f32; MAX_SPRITES * FLOATS],
    n_out: usize,
}

const NO_BULLET: Bullet =
    Bullet { x: 0.0, y: 0.0, vx: 0.0, vy: 0.0, rot: 0.0, kind: 0.0, radius: 0.0, fuse: 0.0 };
const NO_PARTICLE: Particle =
    Particle { x: 0.0, y: 0.0, vx: 0.0, vy: 0.0, age: 0.0, life: 0.0, size: 0.0, kind: 0.0 };
static mut GAME: Game = Game {
    rng: 1,
    mode: Mode::Menu,
    clock: 0.0,
    time: 0.0,
    dead_for: 0.0,
    wave: 0,
    events: 0,
    px: W / 2.0,
    py: H * 0.8,
    bank: 0.0,
    tx: 0.0,
    ty: 0.0,
    rain: 0.0,
    next_pattern: 0.0,
    scroll: 0.0,
    shake: 0.0,
    bullets: [NO_BULLET; MAX_BULLETS],
    n_bullets: 0,
    particles: [NO_PARTICLE; MAX_PARTICLES],
    n_particles: 0,
    order: [0; PLACES],
    place: 0,
    old_place: 0,
    mix: 1.0,
    next_bomb: 0.0,
    scene: [0.0; 6],
    out: [0.0; MAX_SPRITES * FLOATS],
    n_out: 0,
};

impl Game {
    fn rand(&mut self) -> f32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 17;
        self.rng ^= self.rng << 5;
        (self.rng >> 8) as f32 / 16_777_216.0
    }

    fn range(&mut self, lo: f32, hi: f32) -> f32 {
        lo + (hi - lo) * self.rand()
    }

    /// How hard the game is. It climbs smoothly from 0 and levels off near 6,
    /// so a very long run stays hard but never becomes impossible.
    fn level(&self) -> f32 {
        6.0 * (1.0 - (-self.time / 140.0).exp())
    }

    fn bullet_speed(&self) -> f32 {
        100.0 + 8.0 * self.level()
    }

    fn shoot(&mut self, x: f32, y: f32, angle: f32, speed: f32, kind: f32) {
        let (dx, dy) = (x - self.px, y - self.py);
        if self.n_bullets == MAX_BULLETS || dx * dx + dy * dy < SAFE_SPAWN * SAFE_SPAWN {
            return;
        }
        self.bullets[self.n_bullets] = Bullet {
            x,
            y,
            vx: angle.cos() * speed,
            vy: angle.sin() * speed,
            rot: angle,
            kind,
            radius: if kind == DART { 3.5 } else { 4.5 },
            fuse: 0.0,
        };
        self.n_bullets += 1;
    }

    /// Sends out a bomb: a slow bullet that swells up, then bursts into small ones.
    fn shoot_bomb(&mut self) {
        let x = self.range(50.0, W - 50.0);
        let angle = std::f32::consts::FRAC_PI_2 + self.range(-0.45, 0.45);
        self.shoot(x, -18.0, angle, 85.0, BOMB);
        // `shoot` skips bullets that would appear on top of the player.
        if self.n_bullets > 0 && self.bullets[self.n_bullets - 1].kind == BOMB {
            self.bullets[self.n_bullets - 1].fuse = FUSE;
        }
    }

    fn burst(&mut self, bomb: Bullet) {
        let count = 8 + self.level() as u32;
        let turn = self.range(0.0, std::f32::consts::TAU);
        self.particle(Particle { x: bomb.x, y: bomb.y, vx: 0.0, vy: 0.0, age: 0.0, life: 0.4, size: 1.2, kind: RING });
        let speed = 85.0 + 6.0 * self.level();
        for i in 0..count {
            if self.n_bullets == MAX_BULLETS {
                return;
            }
            let a = turn + i as f32 / count as f32 * std::f32::consts::TAU;
            let mini = Bullet { kind: MINI, fuse: 0.0, rot: a, radius: 3.0, vx: a.cos() * speed, vy: a.sin() * speed, ..bomb };
            self.bullets[self.n_bullets] = mini;
            self.n_bullets += 1;
        }
    }

    fn update_bombs(&mut self, dt: f32) {
        let mut i = 0;
        while i < self.n_bullets {
            let b = &mut self.bullets[i];
            if b.kind != BOMB {
                i += 1;
                continue;
            }
            b.fuse -= dt;
            let grown = (1.0 - b.fuse / FUSE).clamp(0.0, 1.0);
            b.radius = 5.0 + (BOMB_RADIUS - 5.0) * grown;
            let b = *b;
            let room = (b.x - self.px).hypot(b.y - self.py) > BURST_ROOM;
            if b.fuse <= 0.0 && room {
                self.n_bullets -= 1;
                self.bullets[i] = self.bullets[self.n_bullets];
                self.burst(b);
            } else {
                i += 1;
            }
        }
    }

    /// One stray bullet from the top edge, or from high up on either side.
    fn shoot_stray(&mut self) {
        let (x, y) = match self.rand() {
            r if r < 0.12 => (-10.0, self.range(-10.0, 150.0)),
            r if r < 0.24 => (W + 10.0, self.range(-10.0, 150.0)),
            _ => (self.range(-10.0, W + 10.0), -10.0),
        };
        // A share of the bullets go for the player, so no spot stays safe.
        let aimed = self.rand() < 0.28;
        let (gx, gy) = if aimed {
            (self.px + self.range(-14.0, 14.0), self.py)
        } else {
            (self.range(-60.0, W + 60.0), self.range(260.0, 720.0))
        };
        let angle = (gy - y).atan2(gx - x);
        let mut speed = self.bullet_speed() * self.range(0.8, 1.25);
        let kind = if aimed {
            ORB_ORANGE
        } else if self.wave >= 2 && self.rand() < 0.2 {
            speed *= 1.35;
            DART
        } else {
            ORB_PINK
        };
        self.shoot(x, y, angle, speed, kind);
    }

    /// A group of bullets in formation. Later waves unlock more shapes.
    fn shoot_pattern(&mut self) {
        let speed = self.bullet_speed();
        let shapes = (self.wave.min(3)) as f32;
        match (self.rand() * shapes) as u32 {
            // A fan that spreads out from one point.
            0 => {
                let x = self.range(30.0, W - 30.0);
                let count = 5 + self.level() as u32;
                let mid = (self.py + 10.0).atan2(self.px - x);
                let spread = 1.7;
                for i in 0..count {
                    let t = i as f32 / (count - 1) as f32 - 0.5;
                    self.shoot(x, -10.0, mid + t * spread, speed, ORB_ORANGE);
                }
            }
            // A curtain with one gap to slip through.
            1 => {
                let gap = self.range(60.0, W - 60.0);
                let half = 52.0 - self.level() * 2.0;
                let mut x = 8.0;
                while x < W {
                    if (x - gap).abs() > half {
                        self.shoot(x, -10.0, std::f32::consts::FRAC_PI_2, speed * 0.85, ORB_PINK);
                    }
                    x += 24.0;
                }
            }
            // Crossfire from both top corners.
            _ => {
                let count = 3 + self.level() as u32 / 2;
                let tilt = self.range(-0.1, 0.1);
                for i in 0..count {
                    let a = 0.35 + tilt + i as f32 * (0.95 / count as f32);
                    self.shoot(-8.0, -8.0, a, speed * 1.2, DART);
                    self.shoot(W + 8.0, -8.0, std::f32::consts::PI - a, speed * 1.2, DART);
                }
            }
        }
    }

    fn particle(&mut self, p: Particle) {
        if self.n_particles < MAX_PARTICLES {
            self.particles[self.n_particles] = p;
            self.n_particles += 1;
        }
    }

    fn explode(&mut self) {
        let (x, y) = (self.px, self.py);
        self.particle(Particle { x, y, vx: 0.0, vy: 0.0, age: 0.0, life: 0.6, size: 2.6, kind: RING });
        for i in 0..64 {
            let a = self.range(0.0, std::f32::consts::TAU);
            let v = self.range(15.0, 190.0);
            let life = self.range(0.35, 1.1);
            let size = self.range(0.4, 1.3);
            let kind = if i % 3 == 0 { SMOKE } else { FIRE };
            self.particle(Particle { x, y, vx: a.cos() * v, vy: a.sin() * v, age: 0.0, life, size, kind });
        }
    }

    fn start(&mut self) {
        self.mode = Mode::Play;
        self.time = 0.0;
        self.dead_for = 0.0;
        self.wave = 0;
        self.events = 0;
        self.px = W / 2.0;
        self.py = H * 0.8;
        self.tx = self.px;
        self.ty = self.py;
        self.bank = 0.0;
        self.rain = 0.0;
        self.next_pattern = 0.0;
        self.shake = 0.0;
        self.n_bullets = 0;
        self.n_particles = 0;
        self.next_bomb = 11.0;
        self.old_place = self.place;
        self.place = self.order[0];
        self.mix = if self.old_place == self.place { 1.0 } else { 0.0 };
    }

    /// Picks the order for the next game. This happens before it starts, so its first
    /// picture has time to load.
    fn shuffle_places(&mut self) {
        for i in 0..PLACES {
            self.order[i] = i;
        }
        for i in (1..PLACES).rev() {
            let j = (self.rand() * (i + 1) as f32) as usize;
            self.order.swap(i, j);
        }
        // Never start in the place where the last game ended.
        if self.order[0] == self.place {
            self.order.swap(0, PLACES - 1);
        }
    }

    fn move_player(&mut self, dt: f32) {
        let old = self.px;
        let (dx, dy) = (self.tx - self.px, self.ty - self.py);
        let dist = (dx * dx + dy * dy).sqrt();
        let reach = PLANE_SPEED * dt;
        let k = if dist > reach { reach / dist } else { 1.0 };
        self.px += dx * k;
        self.py += dy * k;
        self.px = self.px.clamp(18.0, W - 18.0);
        self.py = self.py.clamp(22.0, H - 22.0);
        let lean = ((self.px - old) / dt / BANK_SPEED).clamp(-1.0, 1.0);
        self.bank += (lean - self.bank) * (dt * 12.0).min(1.0);
    }

    fn spawn(&mut self, dt: f32) {
        let wave = (self.time / WAVE_SECONDS) as u32;
        if wave != self.wave {
            self.wave = wave;
            self.events |= EV_WAVE;
            self.next_pattern = 2.0;
            self.old_place = self.place;
            self.place = self.order[wave as usize % PLACES];
            self.mix = 0.0;
        }
        let into_wave = self.time - wave as f32 * WAVE_SECONDS;
        let level = self.level();
        self.next_bomb -= dt;
        if self.next_bomb <= 0.0 && into_wave > WAVE_LULL && into_wave < WAVE_SECONDS - 4.0 {
            self.shoot_bomb();
            self.next_bomb = 8.0 - 0.7 * level;
        }
        if into_wave < WAVE_LULL {
            return;
        }
        self.rain += dt * (1.3 + 1.3 * level);
        while self.rain >= 1.0 {
            self.rain -= 1.0;
            self.shoot_stray();
        }
        if wave > 0 {
            self.next_pattern -= dt;
            if self.next_pattern <= 0.0 {
                self.shoot_pattern();
                self.next_pattern = 5.4 - 0.4 * level;
            }
        }
    }

    fn step(&mut self, dt: f32) {
        self.clock += dt;
        // Wraps where the picture repeats, so there's no visible jump.
        self.scroll = (self.scroll + 60.0 * dt) % SCROLL_LOOP;
        self.shake = (self.shake - dt * 1.8).max(0.0);

        if self.mode == Mode::Play {
            self.time += dt;
            self.move_player(dt);
            self.spawn(dt);
        }
        self.mix = (self.mix + dt / CROSSFADE_SECONDS).min(1.0);
        self.update_bombs(dt);

        let mut hit = false;
        let mut i = 0;
        while i < self.n_bullets {
            let b = &mut self.bullets[i];
            b.x += b.vx * dt;
            b.y += b.vy * dt;
            let gone = b.x < -24.0 || b.x > W + 24.0 || b.y < -24.0 || b.y > H + 24.0;
            if gone {
                self.n_bullets -= 1;
                self.bullets[i] = self.bullets[self.n_bullets];
                continue;
            }
            let (dx, dy) = (b.x - self.px, b.y - self.py);
            let r = b.radius + PLAYER_RADIUS;
            hit |= dx * dx + dy * dy < r * r;
            i += 1;
        }
        if hit && self.mode == Mode::Play {
            self.mode = Mode::Dead;
            self.events |= EV_DIED;
            self.shake = 1.0;
            self.explode();
            self.shuffle_places();
        }

        let mut i = 0;
        while i < self.n_particles {
            let p = &mut self.particles[i];
            p.age += dt;
            if p.age >= p.life {
                self.n_particles -= 1;
                self.particles[i] = self.particles[self.n_particles];
                continue;
            }
            p.x += p.vx * dt;
            p.y += p.vy * dt;
            let drag = 1.0 - 2.2 * dt;
            p.vx *= drag;
            p.vy *= drag;
            i += 1;
        }
    }

    fn sprite(&mut self, x: f32, y: f32, sx: f32, sy: f32, rot: f32, kind: f32, alpha: f32) {
        if self.n_out < MAX_SPRITES {
            let o = self.n_out * FLOATS;
            self.out[o..o + FLOATS].copy_from_slice(&[x, y, sx, sy, rot, kind, alpha]);
            self.n_out += 1;
        }
    }

    /// Lists sprites back to front. Bullets go last so nothing ever hides one.
    fn draw(&mut self) {
        self.n_out = 0;
        let next = if self.mode == Mode::Play { self.order[(self.wave as usize + 1) % PLACES] } else { self.order[0] };
        self.scene = [self.place as f32, self.old_place as f32, self.mix, self.scroll, next as f32, self.shake];
        if self.mode == Mode::Play {
            self.draw_plane();
        }
        self.draw_particles();
        for i in 0..self.n_bullets {
            let b = self.bullets[i];
            let rot = if b.kind == DART { b.rot } else { 0.0 };
            let size = self.bullet_size(&b);
            self.sprite(b.x, b.y, size, size, rot, b.kind, 1.0);
        }
    }

    /// Bombs swell, and flutter just before they burst.
    fn bullet_size(&self, b: &Bullet) -> f32 {
        if b.kind != BOMB {
            return 1.0;
        }
        let flutter = if b.fuse < 0.6 { 0.08 * (self.clock * 45.0).sin() } else { 0.0 };
        b.radius / BOMB_RADIUS + flutter
    }

    fn draw_plane(&mut self) {
        let (x, y) = (self.px, self.py);
        let squeeze = 1.0 - 0.24 * self.bank.abs();
        let tilt = self.bank * 0.09;
        self.sprite(x + 16.0, y + 26.0, squeeze * 0.8, 0.8, tilt, SHADOW, 0.35);
        self.sprite(x, y, squeeze, 1.0, tilt, PLANE, 1.0);
        let blur = 0.8 + 0.2 * (self.clock * 90.0).sin();
        for side in [-1.0, 1.0] {
            let ox = side * 11.5 * squeeze;
            self.sprite(x + ox + 15.0 * tilt, y - 15.0 + ox * tilt, blur, 1.0, 0.0, PROP, 0.75);
        }
        let pulse = 1.0 + 0.12 * (self.clock * 9.0).sin();
        self.sprite(x, y, pulse, pulse, 0.0, CORE, 1.0);
    }

    fn draw_particles(&mut self) {
        for i in 0..self.n_particles {
            let p = self.particles[i];
            let t = p.age / p.life;
            let size = if p.kind == RING { p.size * (0.2 + t) } else { p.size * (1.0 - 0.6 * t) };
            self.sprite(p.x, p.y, size, size, 0.0, p.kind, 1.0 - t * t);
        }
    }
}

fn game() -> &'static mut Game {
    // WebAssembly runs this module on one thread, and no export calls another,
    // so only one reference exists at a time.
    unsafe { &mut *addr_of_mut!(GAME) }
}

#[no_mangle]
pub extern "C" fn init(seed: u32) {
    let g = game();
    g.rng = seed | 1;
    g.shuffle_places();
    g.place = g.order[0];
}

#[no_mangle]
pub extern "C" fn start() {
    game().start();
}

/// Stops the plane where it is.
#[no_mangle]
pub extern "C" fn hold() {
    let g = game();
    g.tx = g.px;
    g.ty = g.py;
}

/// Mouse and touchpad: the plane flies to the pointer.
#[no_mangle]
pub extern "C" fn aim(x: f32, y: f32) {
    aim_at(game(), x, y);
}

fn aim_at(g: &mut Game, x: f32, y: f32) {
    g.tx = x.clamp(18.0, W - 18.0);
    g.ty = y.clamp(22.0, H - 22.0);
}

/// Touch: the plane moves by as much as the finger does, so the finger never has to cover it.
#[no_mangle]
pub extern "C" fn drag(dx: f32, dy: f32) {
    let g = game();
    aim_at(g, g.tx + dx, g.ty + dy);
}

/// Advances the game by `dt` seconds and returns how many sprites to draw.
#[no_mangle]
pub extern "C" fn frame(dt: f32) -> usize {
    let g = game();
    let mut dt = dt.clamp(0.0, 0.05);
    if g.mode == Mode::Dead {
        // Slow motion right after the hit.
        g.dead_for += dt;
        if g.dead_for < 0.7 {
            dt *= 0.35;
        }
    }
    if dt > 0.0 {
        // Small steps, so a fast bullet can't skip past the plane on a slow frame.
        let steps = (dt * 125.0).ceil().max(1.0);
        for _ in 0..steps as u32 {
            g.step(dt / steps);
        }
    }
    g.draw();
    g.n_out
}

#[no_mangle]
pub extern "C" fn sprites() -> *const f32 {
    game().out.as_ptr()
}

/// Returns what happened since the last call: bit 0 died, bit 1 new wave.
#[no_mangle]
pub extern "C" fn take_events() -> u32 {
    std::mem::take(&mut game().events)
}

#[no_mangle]
pub extern "C" fn survived_ms() -> u32 {
    (game().time * 1000.0) as u32
}

#[no_mangle]
pub extern "C" fn wave() -> u32 {
    game().wave + 1
}

#[no_mangle]
pub extern "C" fn place() -> u32 {
    game().place as u32
}

/// Six numbers that describe the view: place, old place, how far the new one has
/// faded in, scroll, next place, shake.
#[no_mangle]
pub extern "C" fn scene() -> *const f32 {
    game().scene.as_ptr()
}

#[cfg(test)]
mod bot;
