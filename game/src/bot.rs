//! A bot that plays the game, to check that every wave can be survived but gets harder.
//! Run it with: cargo test --release -- --nocapture

use super::*;

/// Plays one game and returns the seconds survived.
fn play(seed: u32, plane_speed: f32, reaction: u32) -> f32 {
    let mut g = Box::new(unsafe { std::ptr::read(addr_of_mut!(GAME)) });
    g.rng = seed.wrapping_mul(2_654_435_761) | 1;
    g.start();
    let (mut dx, mut dy) = (0.0, 0.0);
    let mut frame = 0;
    while g.mode == Mode::Play && g.time < 400.0 {
        if frame % reaction == 0 {
            (dx, dy) = best_move(&g, plane_speed);
        }
        let (x, y) = (g.px + dx * plane_speed / 60.0, g.py + dy * plane_speed / 60.0);
        aim_at(&mut g, x, y);
        g.step(1.0 / 120.0);
        g.step(1.0 / 120.0);
        frame += 1;
    }
    g.time
}

fn best_move(g: &Game, plane_speed: f32) -> (f32, f32) {
    let mut best = (f32::MIN, (0.0, 0.0));
    for m in 0..17 {
        let a = m as f32 * std::f32::consts::FRAC_PI_8;
        let (dx, dy) = if m == 16 { (0.0, 0.0) } else { (a.cos(), a.sin()) };
        let mut score = -((g.px + dx * 40.0 - 180.0).abs() + (g.py + dy * 40.0 - 460.0).abs()) / 60.0;
        for b in &g.bullets[..g.n_bullets] {
            for i in 1..15 {
                let t = i as f32 * 0.05;
                let reach = t.min(0.2) * plane_speed;
                let x = (g.px + dx * reach).clamp(18.0, W - 18.0);
                let y = (g.py + dy * reach).clamp(22.0, H - 22.0);
                let d = (b.x + b.vx * t - x).hypot(b.y + b.vy * t - y) - b.radius - PLAYER_RADIUS;
                if d < 2.5 {
                    score -= 100.0 / (t + 0.1);
                } else if d < 18.0 {
                    score -= (18.0 - d) / 20.0;
                }
            }
        }
        if score > best.0 {
            best = (score, (dx, dy));
        }
    }
    best.1
}

#[test]
fn difficulty() {
    for (label, speed, reaction, low, high) in
        [("casual", 300.0, 18, 25.0, 140.0), ("good", 420.0, 10, 70.0, 300.0)]
    {
        let mut runs: Vec<f32> = (1..=40).map(|seed| play(seed, speed, reaction)).collect();
        runs.sort_by(f32::total_cmp);
        let mut deaths = [0; 20];
        runs.iter().for_each(|t| deaths[(t / WAVE_SECONDS) as usize % 20] += 1);
        println!("{label}: min {:.0} median {:.0} max {:.0}, deaths by wave {deaths:?}", runs[0], runs[20], runs[39]);
        assert!(runs[20] > low && runs[20] < high, "{label} bot's median time is {}", runs[20]);
    }
}

/// A long run visits every place once, and a new game starts somewhere new.
#[test]
fn places() {
    let mut g = Box::new(unsafe { std::ptr::read(addr_of_mut!(GAME)) });
    for seed in 1..50 {
        g.rng = seed * 7919 | 1;
        let ended = g.place;
        g.shuffle_places();
        g.start();
        assert!(g.place == g.order[0] && g.place != ended);
        let mut seen = g.order;
        seen.sort_unstable();
        assert!((0..PLACES).all(|i| seen[i] == i));
    }
}
