import streamlit as st
import random
import time
import struct
import math
import io
import base64

st.set_page_config(page_title="🎮 Kids Game Zone!", page_icon="🕹️", layout="centered")

# --- Sound Helpers ---
def _tone(freq, ms, sr=22050, vol=0.5):
    n = int(sr * ms / 1000)
    buf = io.BytesIO()
    ds = n * 2
    buf.write(b'RIFF' + struct.pack('<I', 36 + ds) + b'WAVE' + b'fmt ')
    buf.write(struct.pack('<IHHIIHH', 16, 1, 1, sr, sr * 2, 2, 16) + b'data' + struct.pack('<I', ds))
    for i in range(n):
        e = min(1.0, (n - i) / (n * 0.2))
        buf.write(struct.pack('<h', int(vol * e * math.sin(2 * math.pi * freq * i / sr) * 32767)))
    return buf.getvalue()

def _combine(tones, sr=22050):
    data = b''.join(t[44:] for t in tones)
    buf = io.BytesIO()
    buf.write(b'RIFF' + struct.pack('<I', 36 + len(data)) + b'WAVE' + b'fmt ')
    buf.write(struct.pack('<IHHIIHH', 16, 1, 1, sr, sr * 2, 2, 16) + b'data' + struct.pack('<I', len(data)))
    buf.write(data)
    return base64.b64encode(buf.getvalue()).decode()

SND_WIN = _combine([_tone(523, 120, vol=0.4), _tone(659, 120, vol=0.4), _tone(784, 200, vol=0.5)])
SND_LOSE = _combine([_tone(350, 180, vol=0.4), _tone(250, 260, vol=0.35)])
SND_CLICK = _combine([_tone(880, 80, vol=0.3)])

def play(snd):
    st.html(f'<audio autoplay><source src="data:audio/wav;base64,{snd}" type="audio/wav"></audio>')

# --- CSS ---
st.markdown("""
<style>
.stApp{background:linear-gradient(135deg,#a8edea 0%,#fed6e3 50%,#d4fc79 100%);}
.big-emoji{font-size:80px;text-align:center;}
.card{background:white;border-radius:20px;padding:20px;margin:8px 0;box-shadow:0 6px 20px rgba(0,0,0,.1);text-align:center;}
.card:hover{transform:translateY(-3px);box-shadow:0 10px 30px rgba(0,0,0,.15);}
.title{font-size:28px;font-weight:bold;color:#6c5ce7;text-align:center;margin:10px 0;}
.subtitle{font-size:18px;color:#636e72;text-align:center;}
.score-bar{background:linear-gradient(135deg,#6c5ce7,#a29bfe);color:white;padding:14px;border-radius:15px;text-align:center;font-size:20px;font-weight:bold;}
.win{color:#00b894;font-size:36px;text-align:center;font-weight:bold;}
.lose{color:#d63031;font-size:36px;text-align:center;font-weight:bold;}
.hint-box{background:#fff9c4;padding:14px;border-radius:14px;border-left:5px solid #f9a825;text-align:center;font-size:17px;margin:10px 0;}
.grid-cell{font-size:40px;text-align:center;padding:10px;background:white;border-radius:12px;margin:4px;box-shadow:0 2px 8px rgba(0,0,0,.08);min-height:60px;display:flex;align-items:center;justify-content:center;}
div.stButton>button{font-size:18px;padding:10px 24px;border-radius:14px;font-weight:bold;transition:all .3s;width:100%;}
div.stButton>button:hover{transform:scale(1.05);}
</style>
""", unsafe_allow_html=True)

CHEERS = ["Amazing! 🌟", "You're a star! ⭐", "Fantastic! 🎉", "Great job! 🏆", "Wonderful! 🌈", "Brilliant! 🧠"]
OOPS = ["Almost! Try again! 💪", "So close! 🌟", "Don't give up! 🎯", "Keep trying! ⭐"]

# ── Session defaults ──
_def = {"mode": "menu", "coins": 0, "game": {}}
for k, v in _def.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Session Timer (30 min limit) ──
SESSION_LIMIT_MINUTES = 30
if "session_start" not in st.session_state:
    st.session_state.session_start = time.time()

_elapsed = time.time() - st.session_state.session_start
_remaining = max(0, SESSION_LIMIT_MINUTES * 60 - _elapsed)
_session_expired = _remaining <= 0

def reset_game():
    st.session_state.game = {}

# ═══════════════════════════════════════════
# GAME 1 — Emoji Memory Match
# ═══════════════════════════════════════════
MEMORY_POOL = ["🐶","🐱","🦊","🐸","🐵","🦁","🐧","🐬","🦋","🐢","🐝","🐘","🍎","🍌","🍓","🌈","⭐","🚀","🎸","🌻"]

def init_memory():
    g = st.session_state.game
    if "board" not in g:
        size = 8  # 4 pairs
        picks = random.sample(MEMORY_POOL, size // 2)
        board = picks * 2
        random.shuffle(board)
        g.update({"board": board, "revealed": [False]*size, "first": None, "second": None,
                  "matched": [False]*size, "tries": 0, "done": False, "check_pair": False})

def render_memory():
    init_memory()
    g = st.session_state.game
    st.markdown('<div class="title">🧠 Emoji Memory Match</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Find all matching pairs!</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="hint-box">Tries: {g["tries"]}  |  Pairs found: {sum(g["matched"])//2} / {len(g["board"])//2}</div>', unsafe_allow_html=True)

    # Check pair after rerun
    if g.get("check_pair") and g["first"] is not None and g["second"] is not None:
        i, j = g["first"], g["second"]
        if g["board"][i] == g["board"][j]:
            g["matched"][i] = g["matched"][j] = True
            play(SND_WIN)
        else:
            play(SND_LOSE)
        g["revealed"][i] = g["matched"][i]
        g["revealed"][j] = g["matched"][j]
        g["first"] = g["second"] = None
        g["check_pair"] = False
        if all(g["matched"]):
            g["done"] = True
            st.session_state.coins += 5

    if g["done"]:
        st.markdown(f'<div class="win">{random.choice(CHEERS)}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="subtitle">Completed in {g["tries"]} tries! +5 coins 🪙</div>', unsafe_allow_html=True)
        st.balloons()
        if st.button("🔄 Play Again", key="mem_again", use_container_width=True):
            reset_game(); st.rerun()
        return

    cols_per_row = 4
    board = g["board"]
    for row_start in range(0, len(board), cols_per_row):
        cols = st.columns(cols_per_row)
        for ci, col in enumerate(cols):
            idx = row_start + ci
            if idx >= len(board):
                break
            with col:
                if g["matched"][idx]:
                    st.markdown(f'<div class="grid-cell">{board[idx]}</div>', unsafe_allow_html=True)
                elif g["revealed"][idx]:
                    st.markdown(f'<div class="grid-cell">{board[idx]}</div>', unsafe_allow_html=True)
                else:
                    if st.button("❓", key=f"mem_{idx}", use_container_width=True):
                        play(SND_CLICK)
                        if g["first"] is None:
                            g["first"] = idx
                            g["revealed"][idx] = True
                            st.rerun()
                        elif g["second"] is None and idx != g["first"]:
                            g["second"] = idx
                            g["revealed"][idx] = True
                            g["tries"] += 1
                            g["check_pair"] = True
                            st.rerun()

# ═══════════════════════════════════════════
# GAME 2 — Word Scramble
# ═══════════════════════════════════════════
SCRAMBLE_WORDS = [
    ("CAT","🐱"), ("DOG","🐶"), ("FISH","🐟"), ("BIRD","🐦"), ("FROG","🐸"),
    ("LION","🦁"), ("BEAR","🐻"), ("DUCK","🦆"), ("CAKE","🎂"), ("STAR","⭐"),
    ("MOON","🌙"), ("TREE","🌳"), ("RAIN","🌧️"), ("BOOK","📖"), ("BALL","⚽"),
    ("SHIP","🚢"), ("LAMP","💡"), ("RING","💍"), ("DRUM","🥁"), ("KITE","🪁"),
    ("APPLE","🍎"), ("GRAPE","🍇"), ("HOUSE","🏠"), ("TRAIN","🚂"), ("HORSE","🐴"),
    ("SMILE","😊"), ("CLOUD","☁️"), ("BEACH","🏖️"), ("PLANT","🌱"), ("BREAD","🍞"),
]

def init_scramble():
    g = st.session_state.game
    if "word" not in g:
        word, emoji = random.choice(SCRAMBLE_WORDS)
        letters = list(word)
        random.shuffle(letters)
        while ''.join(letters) == word:
            random.shuffle(letters)
        g.update({"word": word, "emoji": emoji, "scrambled": ''.join(letters),
                  "attempts": 3, "solved": False, "failed": False})

def render_scramble():
    init_scramble()
    g = st.session_state.game
    st.markdown('<div class="title">🔀 Word Scramble</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Unscramble the letters to find the word!</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="big-emoji">{g["emoji"]}</div>', unsafe_allow_html=True)

    # Show scrambled letters as big tiles
    tiles = '  '.join([f'<span style="background:#6c5ce7;color:white;padding:10px 16px;border-radius:12px;font-size:30px;font-weight:bold;margin:4px;">{c}</span>' for c in g["scrambled"]])
    st.markdown(f'<div style="text-align:center;margin:20px 0;">{tiles}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="hint-box">Attempts left: {"❤️" * g["attempts"]}  |  Letters: {len(g["word"])}</div>', unsafe_allow_html=True)

    if g["solved"]:
        play(SND_WIN)
        st.markdown(f'<div class="win">{random.choice(CHEERS)} The word is {g["word"]}!</div>', unsafe_allow_html=True)
        st.balloons()
        if st.button("🔄 Next Word", key="scr_next", use_container_width=True):
            reset_game(); st.rerun()
        return
    if g["failed"]:
        play(SND_LOSE)
        st.markdown(f'<div class="lose">The word was: {g["word"]} {g["emoji"]}</div>', unsafe_allow_html=True)
        if st.button("🔄 Try Another", key="scr_retry", use_container_width=True):
            reset_game(); st.rerun()
        return

    guess = st.text_input("Type your answer:", max_chars=len(g["word"]) + 2, key="scr_input").strip().upper()
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("✅ Check Answer", key="scr_check", use_container_width=True):
            if guess == g["word"]:
                g["solved"] = True
                st.session_state.coins += 3
                st.rerun()
            else:
                g["attempts"] -= 1
                if g["attempts"] <= 0:
                    g["failed"] = True
                st.rerun()

# ═══════════════════════════════════════════
# GAME 3 — Pattern Finder
# ═══════════════════════════════════════════
def gen_pattern():
    ptype = random.choice(["emoji_repeat", "number_seq", "color_seq", "shape_grow"])
    if ptype == "emoji_repeat":
        pool = ["🔴","🔵","🟢","🟡","⭐","🌙","🍎","🌸","💎","🎈"]
        a, b = random.sample(pool, 2)
        seq = [a, b] * 3
        answer = a
        wrong = random.sample([x for x in pool if x not in (a, b)], 3)
        return seq, answer, wrong, "What comes next in the pattern?"
    elif ptype == "number_seq":
        start = random.randint(1, 5)
        step = random.choice([1, 2, 3])
        seq = [str(start + step * i) for i in range(5)]
        answer = str(start + step * 5)
        wrong = [str(int(answer) + d) for d in [-2, 1, 3]]
        return seq, answer, wrong, "What number comes next?"
    elif ptype == "color_seq":
        colors = [("🔴","R"), ("🔵","B"), ("🟢","G"), ("🟡","Y")]
        a, b, c = random.sample(colors, 3)
        seq = [a[0], b[0], c[0], a[0], b[0], c[0], a[0], b[0]]
        answer = c[0]
        wrong = [x[0] for x in colors if x[0] != c[0]][:3]
        return seq, answer, wrong, "What comes next in the color pattern?"
    else:
        shapes = ["⬜","⬜⬜","⬜⬜⬜","⬜⬜⬜⬜"]
        answer = "⬜⬜⬜⬜⬜"
        wrong = ["⬜⬜⬜", "⬜⬜⬜⬜⬜⬜", "⬜"]
        return shapes, answer, wrong, "The blocks are growing! What comes next?"

def init_pattern():
    g = st.session_state.game
    if "seq" not in g:
        seq, answer, wrong, prompt = gen_pattern()
        options = wrong + [answer]
        random.shuffle(options)
        g.update({"seq": seq, "answer": answer, "options": options, "prompt": prompt,
                  "solved": None})

def render_pattern():
    init_pattern()
    g = st.session_state.game
    st.markdown('<div class="title">🔍 Pattern Finder</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="subtitle">{g["prompt"]}</div>', unsafe_allow_html=True)

    # Show sequence
    seq_display = '  '.join([f'<span style="font-size:36px;padding:6px 10px;background:white;border-radius:10px;margin:3px;box-shadow:0 2px 6px rgba(0,0,0,.1);">{s}</span>' for s in g["seq"]])
    st.markdown(f'<div style="text-align:center;margin:20px 0;overflow-x:auto;">{seq_display} <span style="font-size:36px;">❓</span></div>', unsafe_allow_html=True)

    if g["solved"] is not None:
        if g["solved"]:
            play(SND_WIN)
            st.markdown(f'<div class="win">{random.choice(CHEERS)}</div>', unsafe_allow_html=True)
            st.balloons()
        else:
            play(SND_LOSE)
            st.markdown(f'<div class="lose">{random.choice(OOPS)}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="subtitle">Answer: {g["answer"]}</div>', unsafe_allow_html=True)
        if st.button("▶️ Next Pattern", key="pat_next", use_container_width=True):
            reset_game(); st.rerun()
        return

    cols = st.columns(len(g["options"]))
    for i, opt in enumerate(g["options"]):
        with cols[i]:
            if st.button(opt, key=f"pat_{i}", use_container_width=True):
                if opt == g["answer"]:
                    g["solved"] = True
                    st.session_state.coins += 3
                else:
                    g["solved"] = False
                st.rerun()

# ═══════════════════════════════════════════
# GAME 4 — Emoji Story Builder
# ═══════════════════════════════════════════
STORY_TEMPLATES = [
    {"scene": "🌅🏠", "text": "One morning, a little ___ woke up and went to the ___.",
     "blanks": [
         {"options": ["🐱 cat", "🐶 dog", "🐰 bunny", "🐸 frog"], "key": "animal"},
         {"options": ["🏫 school", "🏞️ park", "🏖️ beach", "🏪 shop"], "key": "place"},
     ]},
    {"scene": "🌳🌈", "text": "In the magical forest, a ___ found a ___ under a big tree.",
     "blanks": [
         {"options": ["🦊 fox", "🐻 bear", "🦉 owl", "🐿️ squirrel"], "key": "who"},
         {"options": ["💎 gem", "🗝️ key", "📜 map", "🎁 gift"], "key": "what"},
     ]},
    {"scene": "🚀🌙", "text": "The brave ___ flew a rocket to the ___ and met a friendly ___!",
     "blanks": [
         {"options": ["👧 girl", "👦 boy", "🐱 cat", "🐶 dog"], "key": "hero"},
         {"options": ["🌙 moon", "⭐ star", "🪐 planet", "☀️ sun"], "key": "dest"},
         {"options": ["👽 alien", "🤖 robot", "🧚 fairy", "🐉 dragon"], "key": "friend"},
     ]},
    {"scene": "🏰👑", "text": "Once upon a time, a ___ lived in a big castle and loved to ___.",
     "blanks": [
         {"options": ["👸 princess", "🤴 prince", "🧙 wizard", "🐉 dragon"], "key": "who"},
         {"options": ["💃 dance", "🎨 paint", "📖 read", "🎵 sing"], "key": "hobby"},
     ]},
    {"scene": "🌊🏝️", "text": "On a sunny island, a ___ and a ___ built a ___ together.",
     "blanks": [
         {"options": ["🐵 monkey", "🦜 parrot", "🐢 turtle", "🦀 crab"], "key": "a1"},
         {"options": ["🐬 dolphin", "🐙 octopus", "🐠 fish", "🦈 shark"], "key": "a2"},
         {"options": ["🏠 house", "🚢 boat", "🏖️ sandcastle", "🌉 bridge"], "key": "thing"},
     ]},
]

def init_story():
    g = st.session_state.game
    if "template" not in g:
        g.update({"template": random.choice(STORY_TEMPLATES), "choices": {}, "done": False})

def render_story():
    init_story()
    g = st.session_state.game
    t = g["template"]
    st.markdown('<div class="title">📖 Emoji Story Builder</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Pick emojis to create your own story!</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="big-emoji">{t["scene"]}</div>', unsafe_allow_html=True)

    if g["done"]:
        # Build completed story
        story = t["text"]
        for blank in t["blanks"]:
            choice = g["choices"].get(blank["key"], "___")
            story = story.replace("___", f'<b>{choice}</b>', 1)
        st.markdown(f'<div class="card" style="font-size:22px;line-height:1.8;">{story}</div>', unsafe_allow_html=True)
        play(SND_WIN)
        st.markdown(f'<div class="win">Great story! 📖✨</div>', unsafe_allow_html=True)
        st.balloons()
        st.session_state.coins += 2
        if st.button("📖 New Story", key="story_new", use_container_width=True):
            reset_game(); st.rerun()
        return

    st.markdown(f'<div class="card" style="font-size:20px;">{t["text"]}</div>', unsafe_allow_html=True)
    st.markdown("")

    all_chosen = True
    for i, blank in enumerate(t["blanks"]):
        chosen = g["choices"].get(blank["key"])
        if chosen:
            st.markdown(f'<div class="hint-box">✅ You picked: <b>{chosen}</b></div>', unsafe_allow_html=True)
        else:
            all_chosen = False
            st.markdown(f"**Pick for blank {i+1}:**")
            cols = st.columns(len(blank["options"]))
            for j, opt in enumerate(blank["options"]):
                with cols[j]:
                    if st.button(opt, key=f"story_{blank['key']}_{j}", use_container_width=True):
                        g["choices"][blank["key"]] = opt
                        play(SND_CLICK)
                        st.rerun()
            break  # Show one blank at a time

    if all_chosen:
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            if st.button("📖 See My Story!", key="story_done", use_container_width=True):
                g["done"] = True
                st.rerun()

# ═══════════════════════════════════════════
# GAME 5 — Treasure Hunt (Number Guessing)
# ═══════════════════════════════════════════
def init_treasure():
    g = st.session_state.game
    if "target" not in g:
        mx = 20
        g.update({"target": random.randint(1, mx), "max": mx, "guesses": [], "won": False, "max_tries": 6})

def render_treasure():
    init_treasure()
    g = st.session_state.game
    st.markdown('<div class="title">🗺️ Treasure Hunt</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="subtitle">I\'m thinking of a number between 1 and {g["max"]}. Can you find it?</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="big-emoji">🏴‍☠️💰🗺️</div>', unsafe_allow_html=True)

    tries_left = g["max_tries"] - len(g["guesses"])
    st.markdown(f'<div class="hint-box">Guesses left: {"🔑" * tries_left}{"  " if tries_left else ""}  |  Guesses: {len(g["guesses"])}</div>', unsafe_allow_html=True)

    # Show guess history
    for guess in g["guesses"]:
        if guess < g["target"]:
            st.markdown(f'<div class="card">🔢 {guess} — ⬆️ Go HIGHER!</div>', unsafe_allow_html=True)
        elif guess > g["target"]:
            st.markdown(f'<div class="card">🔢 {guess} — ⬇️ Go LOWER!</div>', unsafe_allow_html=True)

    if g["won"]:
        play(SND_WIN)
        st.markdown(f'<div class="win">🎉 You found the treasure! The number was {g["target"]}!</div>', unsafe_allow_html=True)
        st.balloons()
        if st.button("🗺️ Hunt Again", key="tr_again", use_container_width=True):
            reset_game(); st.rerun()
        return

    if tries_left <= 0:
        play(SND_LOSE)
        st.markdown(f'<div class="lose">The treasure was at number {g["target"]}! 💰</div>', unsafe_allow_html=True)
        if st.button("🗺️ Try Again", key="tr_retry", use_container_width=True):
            reset_game(); st.rerun()
        return

    num = st.number_input("Your guess:", min_value=1, max_value=g["max"], step=1, key="tr_input")
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("🔍 Guess!", key="tr_guess", use_container_width=True):
            if num == g["target"]:
                g["won"] = True
                st.session_state.coins += 5
            else:
                g["guesses"].append(num)
            st.rerun()

# ═══════════════════════════════════════════
# GAME 6 — Odd One Out
# ═══════════════════════════════════════════
ODD_SETS = [
    {"items": ["🍎","🍌","🍇","🐶"], "odd": "🐶", "hint": "Three are fruits, one is an animal!"},
    {"items": ["🚗","🚌","🚂","🌳"], "odd": "🌳", "hint": "Three are vehicles, one is a tree!"},
    {"items": ["🔴","🔵","🟢","⭐"], "odd": "⭐", "hint": "Three are circles, one is a star!"},
    {"items": ["👟","🧦","👒","🍕"], "odd": "🍕", "hint": "Three are things you wear, one is food!"},
    {"items": ["🐱","🐶","🐟","🪑"], "odd": "🪑", "hint": "Three are animals, one is furniture!"},
    {"items": ["✏️","📖","🖍️","🎸"], "odd": "🎸", "hint": "Three are school supplies, one is an instrument!"},
    {"items": ["🌧️","☀️","❄️","🎂"], "odd": "🎂", "hint": "Three are weather, one is a cake!"},
    {"items": ["🍎","🍊","🥕","🍇"], "odd": "🥕", "hint": "Three are fruits, one is a vegetable!"},
    {"items": ["🐦","🦅","🐧","🐍"], "odd": "🐍", "hint": "Three are birds, one is a snake!"},
    {"items": ["🏠","🏫","🏥","🚗"], "odd": "🚗", "hint": "Three are buildings, one is a vehicle!"},
    {"items": ["2","4","6","7"], "odd": "7", "hint": "Three are even numbers, one is odd!"},
    {"items": ["🌙","⭐","☀️","🌊"], "odd": "🌊", "hint": "Three are in the sky, one is in the sea!"},
]

def init_odd():
    g = st.session_state.game
    if "set" not in g:
        s = random.choice(ODD_SETS)
        items = list(s["items"])
        random.shuffle(items)
        g.update({"set": s, "items": items, "solved": None})

def render_odd():
    init_odd()
    g = st.session_state.game
    st.markdown('<div class="title">🤔 Odd One Out</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Which one does NOT belong with the others?</div>', unsafe_allow_html=True)

    # Show items as big tiles
    tiles = ''.join([f'<span style="font-size:56px;padding:12px;margin:8px;">{it}</span>' for it in g["items"]])
    st.markdown(f'<div style="text-align:center;margin:20px 0;">{tiles}</div>', unsafe_allow_html=True)

    if g["solved"] is not None:
        if g["solved"]:
            play(SND_WIN)
            st.markdown(f'<div class="win">{random.choice(CHEERS)}</div>', unsafe_allow_html=True)
            st.balloons()
        else:
            play(SND_LOSE)
            st.markdown(f'<div class="lose">{random.choice(OOPS)}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="subtitle">The odd one was: {g["set"]["odd"]}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="hint-box">💡 {g["set"]["hint"]}</div>', unsafe_allow_html=True)
        if st.button("▶️ Next Round", key="odd_next", use_container_width=True):
            reset_game(); st.rerun()
        return

    cols = st.columns(len(g["items"]))
    for i, item in enumerate(g["items"]):
        with cols[i]:
            if st.button(item, key=f"odd_{i}", use_container_width=True):
                if item == g["set"]["odd"]:
                    g["solved"] = True
                    st.session_state.coins += 3
                else:
                    g["solved"] = False
                st.rerun()

# ═══════════════════════════════════════════
# GAME 7 — Car Champions 🏎️
# ═══════════════════════════════════════════
CARS = [
    {"name": "Sports Car", "emoji": "🏎️", "speed": "⚡ Super Fast", "seats": 2, "use": "Racing",
     "fact": "Sports cars are built for speed and have powerful engines!",
     "features": ["Very fast", "Low to the ground", "2 seats", "Loud engine"]},
    {"name": "SUV", "emoji": "🚙", "speed": "🏃 Fast", "seats": 7, "use": "Family trips",
     "fact": "SUVs are big and tall — great for families and road trips!",
     "features": ["Big and tall", "Lots of space", "7 seats", "Good on rough roads"]},
    {"name": "Pickup Truck", "emoji": "🛻", "speed": "🏃 Fast", "seats": 4, "use": "Carrying stuff",
     "fact": "Pickup trucks have an open bed in the back to carry heavy things!",
     "features": ["Open bed in back", "Strong and tough", "Carries heavy loads", "4 seats"]},
    {"name": "Police Car", "emoji": "🚓", "speed": "⚡ Super Fast", "seats": 4, "use": "Catching bad guys",
     "fact": "Police cars have sirens and flashing lights to keep us safe!",
     "features": ["Has sirens", "Flashing lights", "Black and white", "Very fast"]},
    {"name": "Fire Truck", "emoji": "🚒", "speed": "🏃 Fast", "seats": 6, "use": "Fighting fires",
     "fact": "Fire trucks carry water hoses and ladders to put out fires!",
     "features": ["Has a ladder", "Carries water", "Big and red", "Has a siren"]},
    {"name": "Ambulance", "emoji": "🚑", "speed": "⚡ Super Fast", "seats": 4, "use": "Saving lives",
     "fact": "Ambulances rush sick people to the hospital really fast!",
     "features": ["Has a siren", "Carries patients", "White with a cross", "Medical tools inside"]},
    {"name": "Race Car", "emoji": "🏁", "speed": "🚀 Fastest", "seats": 1, "use": "Racing on tracks",
     "fact": "Race cars can go over 200 miles per hour on special tracks!",
     "features": ["Only 1 seat", "Has a helmet", "Number on the side", "Fastest car"]},
    {"name": "Taxi", "emoji": "🚕", "speed": "🚶 Normal", "seats": 4, "use": "Giving rides",
     "fact": "Taxis take people where they need to go in the city!",
     "features": ["Usually yellow", "Has a meter", "Gives rides", "Drives in cities"]},
    {"name": "Bus", "emoji": "🚌", "speed": "🚶 Normal", "seats": 40, "use": "Carrying many people",
     "fact": "Buses can carry up to 40 people at once — like a whole class!",
     "features": ["Very long", "Many seats", "Stops at bus stops", "Carries lots of people"]},
    {"name": "Monster Truck", "emoji": "🔥", "speed": "🏃 Fast", "seats": 2, "use": "Crushing & jumping",
     "fact": "Monster trucks have HUGE wheels and can jump over other cars!",
     "features": ["Giant wheels", "Can jump high", "Very loud", "Crushes things"]},
    {"name": "Electric Car", "emoji": "🔋", "speed": "⚡ Super Fast", "seats": 5, "use": "Eco-friendly driving",
     "fact": "Electric cars use batteries instead of gas — good for the planet!",
     "features": ["No gas needed", "Very quiet", "Charges like a phone", "Eco-friendly"]},
    {"name": "Convertible", "emoji": "🌞", "speed": "🏃 Fast", "seats": 4, "use": "Fun driving",
     "fact": "Convertibles have a roof that opens so you can feel the wind!",
     "features": ["Roof opens up", "Feel the wind", "Great for sunny days", "Looks cool"]},
]

CAR_CHALLENGES = ["identify", "features", "clue_guess", "speed_compare", "seats_quiz", "match_use"]

def _car_identify():
    """Which car is this?"""
    car = random.choice(CARS)
    others = random.sample([c["name"] for c in CARS if c["name"] != car["name"]], 3)
    opts = others + [car["name"]]
    random.shuffle(opts)
    return {"type": "identify", "emoji": car["emoji"], "prompt": f"What type of vehicle is this?",
            "answer": car["name"], "options": opts, "fact": car["fact"]}

def _car_features():
    """Which feature belongs to this car?"""
    car = random.choice(CARS)
    correct = random.choice(car["features"])
    other_cars = [c for c in CARS if c["name"] != car["name"]]
    wrong_feats = []
    for oc in random.sample(other_cars, min(3, len(other_cars))):
        f = random.choice(oc["features"])
        if f != correct and f not in wrong_feats:
            wrong_feats.append(f)
    wrong_feats = wrong_feats[:3]
    opts = wrong_feats + [correct]
    random.shuffle(opts)
    return {"type": "features", "emoji": car["emoji"],
            "prompt": f"Which feature belongs to the {car['name']} {car['emoji']}?",
            "answer": correct, "options": opts, "fact": car["fact"]}

def _car_clue_guess():
    """Guess the car from clues."""
    car = random.choice(CARS)
    clues = random.sample(car["features"], min(2, len(car["features"])))
    clue_text = " • ".join(clues)
    others = random.sample([c["name"] for c in CARS if c["name"] != car["name"]], 3)
    opts = others + [car["name"]]
    random.shuffle(opts)
    return {"type": "clue_guess", "emoji": "🔍",
            "prompt": f"Guess the vehicle from these clues:\n\n🔎 {clue_text}",
            "answer": car["name"], "options": opts, "fact": car["fact"]}

def _car_speed_compare():
    """Which car is faster?"""
    speed_rank = {"🚀 Fastest": 4, "⚡ Super Fast": 3, "🏃 Fast": 2, "🚶 Normal": 1}
    pair = random.sample(CARS, 2)
    while speed_rank[pair[0]["speed"]] == speed_rank[pair[1]["speed"]]:
        pair = random.sample(CARS, 2)
    faster = max(pair, key=lambda c: speed_rank[c["speed"]])
    slower = min(pair, key=lambda c: speed_rank[c["speed"]])
    return {"type": "speed_compare", "emoji": "🏁",
            "prompt": f"Which is FASTER?\n\n{pair[0]['emoji']} {pair[0]['name']}  vs  {pair[1]['emoji']} {pair[1]['name']}",
            "answer": faster["name"], "options": [pair[0]["name"], pair[1]["name"]],
            "fact": f"The {faster['name']} is {faster['speed']} while the {slower['name']} is {slower['speed']}."}

def _car_seats_quiz():
    """How many seats?"""
    car = random.choice(CARS)
    correct = car["seats"]
    wrongs = list({max(1, correct + d) for d in [-3, -1, 2, 5]} - {correct})[:3]
    opts = wrongs + [correct]
    random.shuffle(opts)
    return {"type": "seats_quiz", "emoji": car["emoji"],
            "prompt": f"How many seats does a {car['name']} {car['emoji']} have?",
            "answer": str(correct), "options": [str(o) for o in opts], "fact": car["fact"]}

def _car_match_use():
    """What is this car used for?"""
    car = random.choice(CARS)
    others = random.sample([c["use"] for c in CARS if c["use"] != car["use"]], 3)
    opts = others + [car["use"]]
    random.shuffle(opts)
    return {"type": "match_use", "emoji": car["emoji"],
            "prompt": f"What is the {car['name']} {car['emoji']} mainly used for?",
            "answer": car["use"], "options": opts, "fact": car["fact"]}

_CAR_GENS = [_car_identify, _car_features, _car_clue_guess, _car_speed_compare, _car_seats_quiz, _car_match_use]

def init_cars():
    g = st.session_state.game
    if "q" not in g:
        g.update({"q": random.choice(_CAR_GENS)(), "answered": False, "correct": None,
                  "round": 0, "car_score": 0, "total_rounds": 8})

def render_cars():
    init_cars()
    g = st.session_state.game
    q = g["q"]

    st.markdown('<div class="title">🏎️ Car Champions</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Test your car knowledge!</div>', unsafe_allow_html=True)

    # Progress
    st.markdown(f'<div class="hint-box">🏁 Round {g["round"]+1} / {g["total_rounds"]}  |  Score: {g["car_score"]}  |  🪙 Earn coins!</div>',
                unsafe_allow_html=True)

    # Game over
    if g["round"] >= g["total_rounds"] and not g["answered"]:
        pct = int(g["car_score"] / g["total_rounds"] * 100)
        bonus = g["car_score"]
        st.session_state.coins += bonus
        if pct >= 80:
            st.markdown(f'<div class="win">🏆 Champion! {g["car_score"]}/{g["total_rounds"]} — +{bonus} coins!</div>', unsafe_allow_html=True)
            st.balloons()
        elif pct >= 50:
            st.markdown(f'<div class="win">🥈 Great run! {g["car_score"]}/{g["total_rounds"]} — +{bonus} coins!</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="subtitle">🏁 {g["car_score"]}/{g["total_rounds"]} — Keep practicing! +{bonus} coins</div>', unsafe_allow_html=True)
        if st.button("🏎️ Race Again", key="car_again", use_container_width=True):
            reset_game(); st.rerun()
        return

    # Show question
    st.markdown(f'<div class="big-emoji">{q["emoji"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="card" style="font-size:22px;">{q["prompt"]}</div>', unsafe_allow_html=True)

    if not g["answered"]:
        cols = st.columns(len(q["options"]))
        for i, opt in enumerate(q["options"]):
            with cols[i]:
                if st.button(opt, key=f"car_{i}", use_container_width=True):
                    g["answered"] = True
                    g["round"] += 1
                    if opt == q["answer"]:
                        g["correct"] = True
                        g["car_score"] += 1
                    else:
                        g["correct"] = False
                    st.rerun()

    if g["answered"]:
        if g["correct"]:
            play(SND_WIN)
            st.markdown(f'<div class="win">{random.choice(CHEERS)}</div>', unsafe_allow_html=True)
        else:
            play(SND_LOSE)
            st.markdown(f'<div class="lose">{random.choice(OOPS)}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="subtitle">Answer: {q["answer"]}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="hint-box">🚗 {q["fact"]}</div>', unsafe_allow_html=True)

        if g["round"] < g["total_rounds"]:
            if st.button("▶️ Next Question", key="car_next", use_container_width=True):
                g["q"] = random.choice(_CAR_GENS)()
                g["answered"] = False
                g["correct"] = None
                st.rerun()
        else:
            if st.button("🏁 See Results", key="car_results", use_container_width=True):
                g["answered"] = False
                st.rerun()


# ═══════════════════════════════════════════
# SIDEBAR & ROUTING
# ═══════════════════════════════════════════
GAMES = {
    "memory":  {"icon": "🧠", "title": "Memory Match",    "desc": "Find emoji pairs",       "render": render_memory},
    "scramble":{"icon": "🔀", "title": "Word Scramble",   "desc": "Unscramble the word",     "render": render_scramble},
    "pattern": {"icon": "🔍", "title": "Pattern Finder",  "desc": "Complete the pattern",    "render": render_pattern},
    "story":   {"icon": "📖", "title": "Story Builder",   "desc": "Create emoji stories",    "render": render_story},
    "treasure":{"icon": "🗺️", "title": "Treasure Hunt",   "desc": "Guess the number",        "render": render_treasure},
    "odd":     {"icon": "🤔", "title": "Odd One Out",     "desc": "Spot what doesn't belong", "render": render_odd},
    "cars":    {"icon": "🏎️", "title": "Car Champions",   "desc": "Test your car knowledge",  "render": render_cars},
}

with st.sidebar:
    st.markdown("## 🕹️ Game Zone")
    st.markdown(f'<div class="score-bar">🪙 Coins: {st.session_state.coins}</div>', unsafe_allow_html=True)
    st.markdown("")

    # Live countdown timer
    _mins_left = int(_remaining // 60)
    _secs_left = int(_remaining % 60)
    _timer_color = "#00b894" if _mins_left >= 10 else "#fdcb6e" if _mins_left >= 5 else "#d63031"
    st.markdown(f"""
    <div style="background:{_timer_color};color:white;padding:12px;border-radius:12px;text-align:center;font-weight:bold;font-size:18px;margin-bottom:8px;">
        ⏱️ <span id="timer">{_mins_left:02d}:{_secs_left:02d}</span>
    </div>
    """, unsafe_allow_html=True)

    # JavaScript live countdown (updates every second without rerun)
    st.html(f"""
    <script>
    (function() {{
        var remaining = {int(_remaining)};
        var timerEl = document.getElementById('timer');
        if (!timerEl || remaining <= 0) return;
        var interval = setInterval(function() {{
            remaining--;
            if (remaining <= 0) {{
                clearInterval(interval);
                if (timerEl) timerEl.textContent = "00:00";
                // Show time's up overlay
                var overlay = document.createElement('div');
                overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.9);z-index:99999;display:flex;align-items:center;justify-content:center;flex-direction:column;';
                overlay.innerHTML = '<div style="text-align:center;color:white;"><div style="font-size:80px;">⏰</div><div style="font-size:36px;font-weight:bold;margin:20px;">Time\\'s Up!</div><div style="font-size:20px;color:#dfe6e9;">Your 30-minute play session is over.<br>Take a break and come back later! 🌟</div></div>';
                document.body.appendChild(overlay);
                return;
            }}
            var m = Math.floor(remaining / 60);
            var s = remaining % 60;
            if (timerEl) timerEl.textContent = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
            // Change color when low
            var parent = timerEl ? timerEl.parentElement : null;
            if (parent) {{
                if (m < 5) parent.style.background = '#d63031';
                else if (m < 10) parent.style.background = '#fdcb6e';
            }}
        }}, 1000);
    }})();
    </script>
    """)

    if st.button("🏠 Main Menu", use_container_width=True, key="sb_menu"):
        st.session_state.mode = "menu"; reset_game(); st.rerun()
    st.markdown("---")
    st.markdown("**Quick Play:**")
    for gk, gv in GAMES.items():
        if st.button(f'{gv["icon"]} {gv["title"]}', use_container_width=True, key=f"sb_{gk}"):
            st.session_state.mode = gk; reset_game(); st.rerun()
    st.markdown("---")
    if st.button("🔄 Reset Coins", use_container_width=True, key="sb_reset"):
        st.session_state.coins = 0; st.rerun()
    st.markdown("---")
    st.image("Dotnetabhishekai.png", width=80)

# ── Menu ──
if _session_expired:
    st.markdown('<div class="big-emoji">⏰</div>', unsafe_allow_html=True)
    st.markdown('<div class="title" style="font-size:32px;color:#d63031;">Time\'s Up!</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Your 30-minute play session is over.<br>Take a break, rest your eyes, and come back later! 🌟</div>', unsafe_allow_html=True)
    st.markdown("")
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.markdown(f'<div class="card"><div style="font-size:24px;">🪙 You earned <b>{st.session_state.coins}</b> coins today!</div></div>', unsafe_allow_html=True)
elif st.session_state.mode == "menu":
    st.markdown('<div class="big-emoji">🕹️🎮🌟</div>', unsafe_allow_html=True)
    st.markdown('<div class="title" style="font-size:36px;">Kids Game Zone!</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Pick a game and start playing! Earn 🪙 coins!</div>', unsafe_allow_html=True)
    st.markdown("")

    keys = list(GAMES.keys())
    for row_start in range(0, len(keys), 3):
        cols = st.columns(3)
        for ci, col in enumerate(cols):
            idx = row_start + ci
            if idx >= len(keys):
                break
            gk = keys[idx]
            gv = GAMES[gk]
            with col:
                st.markdown(f"""
                <div class="card">
                    <div style="font-size:56px;">{gv['icon']}</div>
                    <div class="title" style="font-size:20px;">{gv['title']}</div>
                    <div class="subtitle" style="font-size:15px;">{gv['desc']}</div>
                </div>""", unsafe_allow_html=True)
                if st.button(f"Play {gv['title']}", use_container_width=True, key=f"menu_{gk}"):
                    st.session_state.mode = gk; reset_game(); st.rerun()

# ── Game screens ──
elif st.session_state.mode in GAMES:
    GAMES[st.session_state.mode]["render"]()

# ── Footer ──
import os as _os
_logo_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "Dotnetabhishekai.png")
st.markdown("---")
_fc1, _fc2, _fc3 = st.columns([1, 1, 1])
with _fc2:
    if _os.path.exists(_logo_path):
        st.image(_logo_path, width=120)
    st.markdown("""
    <div style="text-align:center; color:#636e72; font-size:14px;">
        Made with ❤️ by <b>dotnetabhishekai</b>
    </div>
    """, unsafe_allow_html=True)
