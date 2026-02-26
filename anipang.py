"""
🎮 애니팡 스타일 3-매치 퍼즐 게임
선데이토즈 애니팡을 모티브로 한 퍼즐 게임입니다.
"""

import streamlit as st
import streamlit.components.v1 as components
import random
import time
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Set

# 게임 설정
GRID_SIZE = 8
BLOCK_TYPES = ['🐶', '🐱', '🐰', '🐻', '🦊', '🐼', '🐨']
GAME_TIME = 60  # 초

@dataclass
class GameState:
    grid: List[List[str]]
    score: int
    combo: int
    selected: Optional[Tuple[int, int]]
    game_over: bool
    start_time: float
    moves: int
    sound_to_play: str = ""
    line_clears: int = 0
    effect_type: str = ""  # 이펙트 타입

def init_game() -> GameState:
    """게임 초기화"""
    grid = create_valid_grid()
    return GameState(
        grid=grid,
        score=0,
        combo=0,
        selected=None,
        game_over=False,
        start_time=time.time(),
        moves=0,
        sound_to_play="",
        line_clears=0,
        effect_type=""
    )

def create_valid_grid() -> List[List[str]]:
    """매칭이 없는 유효한 그리드 생성"""
    grid = [['' for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            available = BLOCK_TYPES.copy()
            
            if col >= 2:
                if grid[row][col-1] == grid[row][col-2]:
                    if grid[row][col-1] in available:
                        available.remove(grid[row][col-1])
            
            if row >= 2:
                if grid[row-1][col] == grid[row-2][col]:
                    if grid[row-1][col] in available:
                        available.remove(grid[row-1][col])
            
            grid[row][col] = random.choice(available)
    
    return grid

def find_matches(grid: List[List[str]]) -> Tuple[Set[Tuple[int, int]], bool]:
    """3개 이상 매칭된 블록 찾기 + 4개 매칭 시 라인 클리어"""
    matches = set()
    line_clear = False
    
    for row in range(GRID_SIZE):
        col = 0
        while col < GRID_SIZE:
            if not grid[row][col]:
                col += 1
                continue
                
            match_type = grid[row][col]
            match_length = 1
            
            while col + match_length < GRID_SIZE and grid[row][col + match_length] == match_type:
                match_length += 1
            
            if match_length >= 3:
                for c in range(col, col + match_length):
                    matches.add((row, c))
                
                if match_length >= 4:
                    line_clear = True
                    for c in range(GRID_SIZE):
                        matches.add((row, c))
            
            col += max(1, match_length)
    
    for col in range(GRID_SIZE):
        row = 0
        while row < GRID_SIZE:
            if not grid[row][col]:
                row += 1
                continue
                
            match_type = grid[row][col]
            match_length = 1
            
            while row + match_length < GRID_SIZE and grid[row + match_length][col] == match_type:
                match_length += 1
            
            if match_length >= 3:
                for r in range(row, row + match_length):
                    matches.add((r, col))
                
                if match_length >= 4:
                    line_clear = True
                    for r in range(GRID_SIZE):
                        matches.add((r, col))
            
            row += max(1, match_length)
    
    return matches, line_clear

def remove_matches(grid: List[List[str]], matches: Set[Tuple[int, int]]) -> int:
    for row, col in matches:
        grid[row][col] = ''
    return len(matches)

def drop_blocks(grid: List[List[str]]) -> None:
    for col in range(GRID_SIZE):
        empty_row = GRID_SIZE - 1
        for row in range(GRID_SIZE - 1, -1, -1):
            if grid[row][col]:
                if row != empty_row:
                    grid[empty_row][col] = grid[row][col]
                    grid[row][col] = ''
                empty_row -= 1
        
        for row in range(empty_row, -1, -1):
            grid[row][col] = random.choice(BLOCK_TYPES)

def swap_blocks(grid: List[List[str]], pos1: Tuple[int, int], pos2: Tuple[int, int]) -> bool:
    r1, c1 = pos1
    r2, c2 = pos2
    
    if abs(r1 - r2) + abs(c1 - c2) != 1:
        return False
    
    grid[r1][c1], grid[r2][c2] = grid[r2][c2], grid[r1][c1]
    
    matches, _ = find_matches(grid)
    if matches:
        return True
    else:
        grid[r1][c1], grid[r2][c2] = grid[r2][c2], grid[r1][c1]
        return False

def process_matches(state: GameState) -> Tuple[int, str, str]:
    """매칭 처리 및 연쇄 콤보, 사운드/이펙트 타입 반환"""
    total_score = 0
    combo = 0
    sound_type = "match"
    effect_type = "match"
    had_line_clear = False
    
    while True:
        matches, line_clear = find_matches(state.grid)
        if not matches:
            break
        
        combo += 1
        
        if line_clear:
            had_line_clear = True
            state.line_clears += 1
        
        base_score = len(matches) * 10
        combo_bonus = combo * 5
        line_bonus = 50 if line_clear else 0
        score = base_score + (base_score * combo_bonus // 100) + line_bonus
        total_score += score
        
        remove_matches(state.grid, matches)
        drop_blocks(state.grid)
    
    state.combo = max(state.combo, combo)
    
    if had_line_clear:
        sound_type = "line_clear"
        effect_type = "fireworks"
    elif combo >= 3:
        sound_type = "combo3"
        effect_type = "fireworks"
    elif combo >= 2:
        sound_type = "combo2"
        effect_type = "sparkle"
    else:
        sound_type = "match"
        effect_type = "pop"
    
    return total_score, sound_type, effect_type

def has_valid_moves(grid: List[List[str]]) -> bool:
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            if col < GRID_SIZE - 1:
                grid[row][col], grid[row][col+1] = grid[row][col+1], grid[row][col]
                matches, _ = find_matches(grid)
                if matches:
                    grid[row][col], grid[row][col+1] = grid[row][col+1], grid[row][col]
                    return True
                grid[row][col], grid[row][col+1] = grid[row][col+1], grid[row][col]
            
            if row < GRID_SIZE - 1:
                grid[row][col], grid[row+1][col] = grid[row+1][col], grid[row][col]
                matches, _ = find_matches(grid)
                if matches:
                    grid[row][col], grid[row+1][col] = grid[row+1][col], grid[row][col]
                    return True
                grid[row][col], grid[row+1][col] = grid[row+1][col], grid[row][col]
    
    return False

def get_remaining_time(state: GameState) -> int:
    elapsed = time.time() - state.start_time
    remaining = max(0, GAME_TIME - int(elapsed))
    return remaining

# 폭죽 & 파티클 이펙트 JavaScript/HTML
def get_effect_html(effect_type: str) -> str:
    """화려한 비주얼 이펙트 생성"""
    
    effects = {
        "pop": """
        <canvas id="effectCanvas"></canvas>
        <script>
        (function() {
            const canvas = document.getElementById('effectCanvas');
            const ctx = canvas.getContext('2d');
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            
            const particles = [];
            const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE'];
            
            // 팝 파티클 생성
            for(let i = 0; i < 30; i++) {
                particles.push({
                    x: canvas.width / 2 + (Math.random() - 0.5) * 200,
                    y: canvas.height / 2 + (Math.random() - 0.5) * 200,
                    vx: (Math.random() - 0.5) * 15,
                    vy: (Math.random() - 0.5) * 15,
                    size: Math.random() * 15 + 8,
                    color: colors[Math.floor(Math.random() * colors.length)],
                    life: 1,
                    decay: 0.02 + Math.random() * 0.02
                });
            }
            
            function animate() {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                
                let alive = false;
                particles.forEach(p => {
                    if(p.life > 0) {
                        alive = true;
                        ctx.globalAlpha = p.life;
                        ctx.fillStyle = p.color;
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, p.size * p.life, 0, Math.PI * 2);
                        ctx.fill();
                        
                        // 반짝이 효과
                        ctx.fillStyle = 'white';
                        ctx.beginPath();
                        ctx.arc(p.x - p.size/3, p.y - p.size/3, p.size * p.life * 0.3, 0, Math.PI * 2);
                        ctx.fill();
                        
                        p.x += p.vx;
                        p.y += p.vy;
                        p.vy += 0.3;
                        p.life -= p.decay;
                    }
                });
                
                if(alive) requestAnimationFrame(animate);
            }
            animate();
        })();
        </script>
        """,
        
        "sparkle": """
        <canvas id="effectCanvas"></canvas>
        <script>
        (function() {
            const canvas = document.getElementById('effectCanvas');
            const ctx = canvas.getContext('2d');
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            
            const particles = [];
            const colors = ['#FFD700', '#FFF8DC', '#FFFACD', '#FFEFD5', '#FFE4B5', '#FF69B4', '#00CED1'];
            
            // 스파클 파티클 생성
            for(let i = 0; i < 50; i++) {
                const angle = (Math.PI * 2 * i) / 50;
                const speed = 3 + Math.random() * 8;
                particles.push({
                    x: canvas.width / 2,
                    y: canvas.height / 2,
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    size: Math.random() * 6 + 3,
                    color: colors[Math.floor(Math.random() * colors.length)],
                    life: 1,
                    decay: 0.015 + Math.random() * 0.015,
                    rotation: Math.random() * Math.PI * 2
                });
            }
            
            function drawStar(x, y, size, rotation) {
                ctx.save();
                ctx.translate(x, y);
                ctx.rotate(rotation);
                ctx.beginPath();
                for(let i = 0; i < 4; i++) {
                    ctx.moveTo(0, 0);
                    ctx.lineTo(size, 0);
                    ctx.rotate(Math.PI / 2);
                }
                ctx.stroke();
                ctx.restore();
            }
            
            function animate() {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                
                let alive = false;
                particles.forEach(p => {
                    if(p.life > 0) {
                        alive = true;
                        ctx.globalAlpha = p.life;
                        ctx.strokeStyle = p.color;
                        ctx.lineWidth = 2;
                        drawStar(p.x, p.y, p.size * p.life * 3, p.rotation);
                        
                        ctx.fillStyle = p.color;
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, p.size * p.life, 0, Math.PI * 2);
                        ctx.fill();
                        
                        p.x += p.vx;
                        p.y += p.vy;
                        p.vx *= 0.98;
                        p.vy *= 0.98;
                        p.rotation += 0.1;
                        p.life -= p.decay;
                    }
                });
                
                if(alive) requestAnimationFrame(animate);
            }
            animate();
        })();
        </script>
        """,
        
        "fireworks": """
        <canvas id="effectCanvas"></canvas>
        <script>
        (function() {
            const canvas = document.getElementById('effectCanvas');
            const ctx = canvas.getContext('2d');
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            
            const fireworks = [];
            const particles = [];
            const colors = [
                ['#FF0000', '#FF6600', '#FFFF00'],
                ['#00FF00', '#00FFFF', '#0066FF'],
                ['#FF00FF', '#FF0099', '#FF66FF'],
                ['#FFD700', '#FFA500', '#FF4500'],
                ['#00CED1', '#40E0D0', '#48D1CC']
            ];
            
            // 여러 폭죽 발사
            for(let f = 0; f < 5; f++) {
                setTimeout(() => {
                    const colorSet = colors[Math.floor(Math.random() * colors.length)];
                    const x = canvas.width * (0.2 + Math.random() * 0.6);
                    const y = canvas.height * (0.2 + Math.random() * 0.4);
                    
                    // 폭죽 폭발 파티클
                    for(let i = 0; i < 80; i++) {
                        const angle = (Math.PI * 2 * i) / 80 + Math.random() * 0.5;
                        const speed = 2 + Math.random() * 10;
                        particles.push({
                            x: x,
                            y: y,
                            vx: Math.cos(angle) * speed,
                            vy: Math.sin(angle) * speed,
                            size: Math.random() * 4 + 2,
                            color: colorSet[Math.floor(Math.random() * colorSet.length)],
                            life: 1,
                            decay: 0.008 + Math.random() * 0.012,
                            trail: []
                        });
                    }
                    
                    // 반짝이 파티클
                    for(let i = 0; i < 30; i++) {
                        const angle = Math.random() * Math.PI * 2;
                        const speed = Math.random() * 6;
                        particles.push({
                            x: x,
                            y: y,
                            vx: Math.cos(angle) * speed,
                            vy: Math.sin(angle) * speed,
                            size: Math.random() * 3 + 1,
                            color: '#FFFFFF',
                            life: 1,
                            decay: 0.02 + Math.random() * 0.02,
                            sparkle: true
                        });
                    }
                }, f * 150);
            }
            
            function animate() {
                ctx.fillStyle = 'rgba(0, 0, 0, 0.1)';
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                
                let alive = false;
                particles.forEach(p => {
                    if(p.life > 0) {
                        alive = true;
                        
                        // 꼬리 효과
                        if(p.trail) {
                            p.trail.push({x: p.x, y: p.y, life: p.life});
                            if(p.trail.length > 10) p.trail.shift();
                            
                            p.trail.forEach((t, i) => {
                                ctx.globalAlpha = t.life * (i / p.trail.length) * 0.5;
                                ctx.fillStyle = p.color;
                                ctx.beginPath();
                                ctx.arc(t.x, t.y, p.size * 0.5, 0, Math.PI * 2);
                                ctx.fill();
                            });
                        }
                        
                        ctx.globalAlpha = p.life;
                        
                        // 반짝이 효과
                        if(p.sparkle) {
                            ctx.fillStyle = p.color;
                            const flicker = Math.random() > 0.5 ? 1 : 0.3;
                            ctx.globalAlpha = p.life * flicker;
                        }
                        
                        // 메인 파티클
                        ctx.fillStyle = p.color;
                        ctx.shadowColor = p.color;
                        ctx.shadowBlur = 10;
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, p.size * p.life, 0, Math.PI * 2);
                        ctx.fill();
                        ctx.shadowBlur = 0;
                        
                        // 빛나는 중심
                        ctx.fillStyle = 'rgba(255,255,255,0.8)';
                        ctx.beginPath();
                        ctx.arc(p.x, p.y, p.size * p.life * 0.4, 0, Math.PI * 2);
                        ctx.fill();
                        
                        p.x += p.vx;
                        p.y += p.vy;
                        p.vy += 0.15; // 중력
                        p.vx *= 0.99;
                        p.life -= p.decay;
                    }
                });
                
                if(alive) requestAnimationFrame(animate);
            }
            animate();
        })();
        </script>
        """,
        
        "gameover": """
        <canvas id="effectCanvas"></canvas>
        <script>
        (function() {
            const canvas = document.getElementById('effectCanvas');
            const ctx = canvas.getContext('2d');
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            
            const confetti = [];
            const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE', '#FFD700', '#FF69B4'];
            
            // 색종이 생성
            for(let i = 0; i < 150; i++) {
                confetti.push({
                    x: Math.random() * canvas.width,
                    y: -20 - Math.random() * 300,
                    vx: (Math.random() - 0.5) * 3,
                    vy: Math.random() * 3 + 2,
                    size: Math.random() * 10 + 5,
                    color: colors[Math.floor(Math.random() * colors.length)],
                    rotation: Math.random() * Math.PI * 2,
                    rotationSpeed: (Math.random() - 0.5) * 0.2,
                    life: 1,
                    type: Math.floor(Math.random() * 3) // 0: 사각형, 1: 원, 2: 별
                });
            }
            
            function drawStar(x, y, size, rotation) {
                ctx.save();
                ctx.translate(x, y);
                ctx.rotate(rotation);
                ctx.beginPath();
                for(let i = 0; i < 5; i++) {
                    ctx.lineTo(0, -size);
                    ctx.rotate(Math.PI / 5);
                    ctx.lineTo(0, -size * 0.5);
                    ctx.rotate(Math.PI / 5);
                }
                ctx.closePath();
                ctx.fill();
                ctx.restore();
            }
            
            let frame = 0;
            function animate() {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                frame++;
                
                let alive = false;
                confetti.forEach(c => {
                    if(c.y < canvas.height + 50 && c.life > 0) {
                        alive = true;
                        ctx.globalAlpha = c.life;
                        ctx.fillStyle = c.color;
                        
                        ctx.save();
                        ctx.translate(c.x, c.y);
                        ctx.rotate(c.rotation);
                        
                        if(c.type === 0) {
                            ctx.fillRect(-c.size/2, -c.size/2, c.size, c.size * 0.6);
                        } else if(c.type === 1) {
                            ctx.beginPath();
                            ctx.arc(0, 0, c.size/2, 0, Math.PI * 2);
                            ctx.fill();
                        } else {
                            ctx.restore();
                            drawStar(c.x, c.y, c.size/2, c.rotation);
                            ctx.save();
                        }
                        
                        ctx.restore();
                        
                        c.x += c.vx + Math.sin(frame * 0.05 + c.y * 0.01) * 0.5;
                        c.y += c.vy;
                        c.rotation += c.rotationSpeed;
                        c.vy += 0.05;
                        
                        if(c.y > canvas.height - 100) {
                            c.life -= 0.02;
                        }
                    }
                });
                
                if(alive) requestAnimationFrame(animate);
            }
            animate();
        })();
        </script>
        """
    }
    
    style = """
    <style>
        #effectCanvas {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none;
            z-index: 9999;
        }
    </style>
    """
    
    return style + effects.get(effect_type, "")

# 사운드 JavaScript
def get_sound_js(sound_type: str) -> str:
    sounds = {
        "match": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.frequency.setValueAtTime(800, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(400, ctx.currentTime + 0.1);
            gain.gain.setValueAtTime(0.3, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.1);
            osc.start(ctx.currentTime);
            osc.stop(ctx.currentTime + 0.1);
        """,
        "combo2": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            for(let i = 0; i < 2; i++) {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.frequency.setValueAtTime(600 + i * 200, ctx.currentTime + i * 0.08);
                osc.frequency.exponentialRampToValueAtTime(400 + i * 200, ctx.currentTime + i * 0.08 + 0.1);
                gain.gain.setValueAtTime(0.25, ctx.currentTime + i * 0.08);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + i * 0.08 + 0.1);
                osc.start(ctx.currentTime + i * 0.08);
                osc.stop(ctx.currentTime + i * 0.08 + 0.1);
            }
        """,
        "combo3": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const notes = [523, 659, 784, 1047];
            notes.forEach((freq, i) => {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.frequency.setValueAtTime(freq, ctx.currentTime + i * 0.08);
                gain.gain.setValueAtTime(0.2, ctx.currentTime + i * 0.08);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + i * 0.08 + 0.15);
                osc.start(ctx.currentTime + i * 0.08);
                osc.stop(ctx.currentTime + i * 0.08 + 0.15);
            });
        """,
        "line_clear": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc1 = ctx.createOscillator();
            const gain1 = ctx.createGain();
            osc1.type = 'sawtooth';
            osc1.connect(gain1);
            gain1.connect(ctx.destination);
            osc1.frequency.setValueAtTime(200, ctx.currentTime);
            osc1.frequency.exponentialRampToValueAtTime(2000, ctx.currentTime + 0.3);
            gain1.gain.setValueAtTime(0.15, ctx.currentTime);
            gain1.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.3);
            osc1.start(ctx.currentTime);
            osc1.stop(ctx.currentTime + 0.3);
            
            const melody = [784, 988, 1175, 1568];
            melody.forEach((freq, i) => {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'square';
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.frequency.setValueAtTime(freq, ctx.currentTime + 0.1 + i * 0.1);
                gain.gain.setValueAtTime(0.1, ctx.currentTime + 0.1 + i * 0.1);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.1 + i * 0.1 + 0.2);
                osc.start(ctx.currentTime + 0.1 + i * 0.1);
                osc.stop(ctx.currentTime + 0.1 + i * 0.1 + 0.2);
            });
        """,
        "select": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.frequency.setValueAtTime(440, ctx.currentTime);
            gain.gain.setValueAtTime(0.1, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.05);
            osc.start(ctx.currentTime);
            osc.stop(ctx.currentTime + 0.05);
        """,
        "gameover": """
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            // 팡파레
            const fanfare = [784, 784, 784, 1047, 880, 988, 1047];
            const durations = [0.15, 0.15, 0.15, 0.4, 0.15, 0.15, 0.5];
            let time = 0;
            fanfare.forEach((freq, i) => {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'square';
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.frequency.setValueAtTime(freq, ctx.currentTime + time);
                gain.gain.setValueAtTime(0.15, ctx.currentTime + time);
                gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + time + durations[i]);
                osc.start(ctx.currentTime + time);
                osc.stop(ctx.currentTime + time + durations[i]);
                time += durations[i];
            });
        """
    }
    return sounds.get(sound_type, "")

# Streamlit 앱 설정
st.set_page_config(
    page_title="🎮 애니팡 퍼즐",
    page_icon="🎮",
    layout="centered"
)

# CSS 스타일
st.markdown("""
<style>
    .main {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        min-height: 100vh;
    }
    
    .stButton > button {
        width: 60px;
        height: 60px;
        font-size: 32px;
        border-radius: 15px;
        border: 3px solid rgba(255,255,255,0.2);
        background: linear-gradient(145deg, #2d2d44 0%, #1a1a2e 100%);
        box-shadow: 0 4px 15px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.1);
        transition: all 0.2s ease;
        padding: 0;
        margin: 2px;
    }
    
    .stButton > button:hover {
        transform: scale(1.1);
        box-shadow: 0 6px 25px rgba(100,100,255,0.4);
        border-color: rgba(255,215,0,0.5);
    }
    
    .selected-btn > button {
        border: 3px solid #FFD700 !important;
        box-shadow: 0 0 30px #FFD700, 0 0 60px rgba(255,215,0,0.3) !important;
        transform: scale(1.15);
        animation: pulse 0.5s ease-in-out infinite alternate;
    }
    
    @keyframes pulse {
        from { box-shadow: 0 0 20px #FFD700; }
        to { box-shadow: 0 0 40px #FFD700, 0 0 60px rgba(255,215,0,0.5); }
    }
    
    .score-box {
        background: linear-gradient(145deg, #FFD700 0%, #FFA500 100%);
        padding: 15px 30px;
        border-radius: 20px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(255,215,0,0.4);
        margin: 10px 0;
    }
    
    .score-text {
        font-size: 28px;
        font-weight: bold;
        color: #1a1a2e;
        text-shadow: 1px 1px 2px rgba(255,255,255,0.5);
    }
    
    .time-box {
        background: linear-gradient(145deg, #FF6B6B 0%, #FF4757 100%);
        padding: 10px 25px;
        border-radius: 15px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(255,75,75,0.4);
    }
    
    .time-text {
        font-size: 24px;
        font-weight: bold;
        color: white;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .combo-box {
        background: linear-gradient(145deg, #a855f7 0%, #7c3aed 100%);
        padding: 8px 20px;
        border-radius: 12px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(168,85,247,0.4);
    }
    
    .line-clear-box {
        background: linear-gradient(145deg, #10b981 0%, #059669 100%);
        padding: 8px 20px;
        border-radius: 12px;
        text-align: center;
        margin-top: 5px;
        box-shadow: 0 4px 15px rgba(16,185,129,0.4);
    }
    
    .title {
        text-align: center;
        font-size: 48px;
        font-weight: bold;
        background: linear-gradient(90deg, #FFD700, #FF6B6B, #4ECDC4, #45B7D1, #FFD700);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: shine 3s linear infinite;
        margin-bottom: 20px;
        text-shadow: none;
    }
    
    @keyframes shine {
        to { background-position: 200% center; }
    }
    
    .game-over-box {
        background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
        padding: 40px;
        border-radius: 25px;
        text-align: center;
        box-shadow: 0 8px 40px rgba(0,0,0,0.5);
        border: 3px solid #FFD700;
        animation: glow 2s ease-in-out infinite alternate;
    }
    
    @keyframes glow {
        from { box-shadow: 0 0 20px rgba(255,215,0,0.3); }
        to { box-shadow: 0 0 40px rgba(255,215,0,0.6); }
    }
    
    .instruction {
        background: rgba(255,255,255,0.05);
        padding: 15px;
        border-radius: 15px;
        color: #aaa;
        font-size: 14px;
        text-align: center;
        border: 1px solid rgba(255,255,255,0.1);
        backdrop-filter: blur(10px);
    }
    
    div[data-testid="column"] {
        padding: 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# 세션 상태 초기화
if 'game_state' not in st.session_state:
    st.session_state.game_state = init_game()

if 'play_sound' not in st.session_state:
    st.session_state.play_sound = ""

if 'play_effect' not in st.session_state:
    st.session_state.play_effect = ""

def handle_click(row: int, col: int):
    state = st.session_state.game_state
    
    if state.game_over:
        return
    
    if state.selected is None:
        state.selected = (row, col)
        st.session_state.play_sound = "select"
    else:
        if state.selected == (row, col):
            state.selected = None
        else:
            if swap_blocks(state.grid, state.selected, (row, col)):
                state.moves += 1
                score, sound_type, effect_type = process_matches(state)
                state.score += score
                st.session_state.play_sound = sound_type
                st.session_state.play_effect = effect_type
            state.selected = None

def restart_game():
    st.session_state.game_state = init_game()
    st.session_state.play_sound = ""
    st.session_state.play_effect = ""

# 메인 UI
st.markdown('<div class="title">🎮 애니팡 퍼즐 🎮</div>', unsafe_allow_html=True)

state = st.session_state.game_state

# 시간 체크
remaining_time = get_remaining_time(state)
if remaining_time <= 0 and not state.game_over:
    state.game_over = True
    st.session_state.play_sound = "gameover"
    st.session_state.play_effect = "gameover"

# 사운드 & 이펙트 재생
if st.session_state.play_sound or st.session_state.play_effect:
    sound_js = get_sound_js(st.session_state.play_sound) if st.session_state.play_sound else ""
    effect_html = get_effect_html(st.session_state.play_effect) if st.session_state.play_effect else ""
    
    combined_html = f"""
    {effect_html}
    <script>
    (function() {{
        try {{
            {sound_js}
        }} catch(e) {{
            console.log('Sound error:', e);
        }}
    }})();
    </script>
    """
    
    components.html(combined_html, height=0)
    st.session_state.play_sound = ""
    st.session_state.play_effect = ""

# 상단 정보 표시
col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    st.markdown(f'''
        <div class="score-box">
            <div class="score-text">⭐ {state.score:,}</div>
        </div>
    ''', unsafe_allow_html=True)

with col2:
    time_color = "#FF4757" if remaining_time <= 10 else "#FF6B6B"
    st.markdown(f'''
        <div class="time-box" style="background: linear-gradient(145deg, {time_color} 0%, #FF4757 100%);">
            <div class="time-text">⏱️ {remaining_time}초</div>
        </div>
    ''', unsafe_allow_html=True)

with col3:
    st.markdown(f'''
        <div class="combo-box">
            <div style="color: white; font-size: 16px; font-weight: bold;">
                🔥 콤보: {state.combo}
            </div>
        </div>
        <div class="line-clear-box">
            <div style="color: white; font-size: 14px; font-weight: bold;">
                💥 라인클리어: {state.line_clears}
            </div>
        </div>
    ''', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

if state.game_over:
    st.markdown(f'''
        <div class="game-over-box">
            <h1 style="color: #FFD700; font-size: 42px;">🎉 게임 종료! 🎉</h1>
            <h2 style="color: white; font-size: 32px;">최종 점수: {state.score:,}점</h2>
            <p style="color: #aaa; font-size: 18px;">
                총 {state.moves}번 이동 | 최대 콤보 {state.combo} | 라인클리어 {state.line_clears}회
            </p>
        </div>
    ''', unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🔄 다시 시작", key="restart", use_container_width=True):
            restart_game()
            st.rerun()
else:
    grid_container = st.container()
    
    with grid_container:
        for row in range(GRID_SIZE):
            cols = st.columns(GRID_SIZE)
            for col in range(GRID_SIZE):
                with cols[col]:
                    block = state.grid[row][col]
                    is_selected = state.selected == (row, col)
                    
                    if is_selected:
                        st.markdown('<div class="selected-btn">', unsafe_allow_html=True)
                    
                    if st.button(
                        block,
                        key=f"btn_{row}_{col}",
                        use_container_width=True
                    ):
                        handle_click(row, col)
                        st.rerun()
                    
                    if is_selected:
                        st.markdown('</div>', unsafe_allow_html=True)

# 게임 설명
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('''
    <div class="instruction">
        <b>🎯 게임 방법</b><br>
        인접한 블록을 클릭해서 교환하여 같은 동물 3개 이상을 맞추세요!<br>
        <b>💥 4개 이상 맞추면 해당 줄 전체가 터집니다!</b><br>
        연속으로 매칭하면 콤보 보너스 + 화려한 폭죽 효과! 🎆
    </div>
''', unsafe_allow_html=True)

# 유효한 이동이 없으면 그리드 재생성
if not state.game_over and not has_valid_moves(state.grid):
    state.grid = create_valid_grid()
    st.rerun()

# 자동 새로고침
if not state.game_over:
    time.sleep(0.1)
    st.rerun()
