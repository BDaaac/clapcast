import ctypes
import json
import threading
from pathlib import Path

import numpy as np
import pytest

import actions
import lang
import poses
import skin
import store
from clap import ClapDetector

PALM, FIST = json.loads(
    (Path(__file__).parent / "default_commands.json").read_text(encoding="utf-8"))[0]["steps"]


def fold(pose, fingers):
    """Ладонь с пальцами, согнутыми как у кулака (2=указательный ... 5=мизинец)."""
    out = {k: [list(p) for p in v] for k, v in pose.items()}
    for f in fingers:
        base = 4 * f - 3
        for key in out:
            root = np.array(out[key][base])
            for j, k in ((1, 0.5), (2, 0.2), (3, -0.3)):
                out[key][base + j] = list(root + k * (np.array(out[key][base + 1]) - root))
    return out


VICTORY = fold(PALM, [4, 5])
POINT = fold(PALM, [3, 4, 5])


def cmd(name, *steps, enabled=True):
    return {"id": name, "steps": list(steps), "enabled": enabled}


def play(commands, *parts):
    """parts: (поза, секунды) при 30 кадрах в секунду."""
    m, now, fired = poses.Matcher(commands), 0.0, []
    for pose, sec in parts:
        for _ in range(round(sec * 30)):
            hit = m.update(pose, now)
            now += 1 / 30
            if hit:
                fired.append(hit)
    return fired


CLOSE = cmd("close", PALM, FIST)
THUMB = fold(PALM, [2, 3, 4, 5])     # четыре пальца сжаты, большой отставлен


def test_fist_and_thumb_up_are_different():
    assert poses.distance(poses.features(FIST), poses.features(THUMB)) > 1.3 * poses.MATCH
    every = [cmd("windows", FIST, THUMB), CLOSE]
    assert play(every, (FIST, .5), (THUMB, 1)) == ["windows"]
    assert play(every, (FIST, 3)) == []
    assert play(every, (PALM, .5), (FIST, 1)) == ["close"]
    for i in range(20):     # дрожание точек не превращает кулак в другую позу
        assert poses.same_pose(FIST, shaky(FIST, i, 0.004))


def test_different_poses_are_far_apart():
    items = [PALM, FIST, VICTORY, POINT]
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            assert not poses.same_pose(a, b)
        assert poses.same_pose(a, a)


def test_sequence():
    assert play([CLOSE], (PALM, .5), (FIST, 2)) == ["close"]
    assert play([CLOSE], (PALM, .5), (None, .3), (FIST, 1)) == ["close"]
    assert play([CLOSE], (PALM, 5), (FIST, 1)) == ["close"]
    assert play([CLOSE], (PALM, .5), (None, 1.5), (FIST, 1)) == []
    assert play([CLOSE], (FIST, 1), (PALM, 1)) == []
    assert play([CLOSE], (FIST, 3)) == []


def test_sequence_again_after_cooldown():
    once = [(PALM, .5), (FIST, .5)]
    assert play([CLOSE], *once, (None, 1.5), *once) == ["close", "close"]
    # тот же жест сразу: сначала небольшая пауза, потом снова работает
    assert play([CLOSE], *once, *once) == ["close"]
    assert play([CLOSE], *once, (PALM, 1.2), (FIST, .5)) == ["close", "close"]


def test_hold_single_pose_fires_once():
    v = cmd("v", VICTORY)
    assert play([v], (VICTORY, .5)) == []
    assert play([v], (VICTORY, 6)) == ["v"]
    assert play([v], (VICTORY, 1), (None, 2), (VICTORY, 1)) == ["v", "v"]
    assert play([v], (POINT, 3), (PALM, 3), (FIST, 3)) == []


def test_commands_do_not_interfere():
    every = [CLOSE, cmd("open", FIST, PALM), cmd("v", VICTORY), cmd("p", POINT)]
    assert play(every, (PALM, .3), (FIST, .3), (None, 2), (FIST, .3), (PALM, .3)) == ["close", "open"]
    assert play(every, (VICTORY, 1), (None, 2), (POINT, 1)) == ["v", "p"]
    # кулак после «ладонь -> кулак» не должен запустить команду «держать кулак»
    assert play([CLOSE, cmd("f", FIST)], (PALM, .3), (FIST, 5)) == ["close"]


def shaky(pose, seed, sigma=0.002):
    """Та же поза с дрожанием точек (sigma в метрах)."""
    rng = np.random.default_rng(seed)
    return {"points": pose["points"],
            "world": (np.array(pose["world"]) + rng.normal(0, sigma, (21, 3))).tolist()}


def test_single_lost_frames_do_not_break_gesture():
    v, m, fired = cmd("v", VICTORY), None, []
    m = poses.Matcher([v])
    for i in range(40):
        fired.append(m.update(None if i % 5 == 4 else VICTORY, i / 30))
    assert fired.count("v") == 1


def test_build_step():
    step = poses.build_step([shaky(VICTORY, i) for i in range(30)])
    assert poses.same_pose(step, VICTORY) and 1 <= len(step["samples"]) <= poses.MAX_SAMPLES
    json.dumps(step)
    assert play([cmd("v", step)], (VICTORY, 2)) == ["v"]
    assert poses.build_step([VICTORY] * 3) is None                  # руки почти не было
    assert poses.build_step([VICTORY] * 10 + [FIST] * 10) is None   # рука двигалась


def test_status_shows_progress():
    m = poses.Matcher([CLOSE])
    for i in range(5):
        m.update(PALM, i / 30)
    assert (m.status["command"], m.status["step"], m.status["progress"]) == ("close", 1, 0.5)
    m.update(None, 5)
    m.update(None, 6)
    for i in range(4):
        m.update(None, 7 + i)
    assert m.status == poses.IDLE


PALMS = {**PALM, "kind": "palms"}


def at(pose, x, size=100):
    """Поза с центром в x и ладонью длиной size пикселей."""
    p = np.array(pose["points"], float)
    k = size / np.mean([np.linalg.norm(p[i] - p[0]) for i in (5, 9, 13, 17)])
    p = (p - p[[0, 5, 9, 13, 17]].mean(axis=0)) * k + [x, 300]
    return {"points": p.tolist(), "world": pose["world"]}


def pair(gap, pose=PALM):
    return [at(pose, 500 - gap * 50), at(pose, 500 + gap * 50)]


def approach(start, stop, sec=0.4, pose=PALM):
    n = round(sec * 30)
    return [pair(g, pose) for g in np.linspace(start, stop, n)]


def play_hands(frames, *more):
    m, fired = poses.Matcher([cmd("lock", PALMS), *more]), []
    for i, hands in enumerate(frames):
        hit = m.update(hands[0] if hands else None, i / 30, hands)
        if hit:
            fired.append(hit)
    return fired


def test_palms_together():
    merged = [at(FIST, 500)]
    for held in (pair(0.4), merged, []):        # камера видит две руки, одну или ни одной
        assert play_hands(approach(4, 1) + [held] * 30) == ["lock"]
    assert play_hands(approach(4, 1) + [merged, [], pair(0.5)] * 10) == ["lock"]
    assert play_hands(approach(4, 1) + [merged] * 150) == ["lock"]          # один раз
    again = approach(4, 1) + [merged] * 30
    assert play_hands(again + approach(1, 4) + [pair(4)] * 45 + again) == ["lock"] * 2


def test_palms_fire_at_once_and_again():
    merged = [at(FIST, 500)]
    assert play_hands(approach(4, 1) + [merged] * 8) == ["lock"]
    # руки убрали, вторая попытка без широко разведённых ладоней
    second = approach(1.3, .8, .3) + [merged] * 10
    assert play_hands(approach(4, 1) + [merged] * 10 + [[]] * 30 + second) == ["lock"] * 2
    # руки появились уже сложенными: это может быть телефон в руках или руки у подбородка
    left, right = pair(0.5)
    seen = [{**left, "side": "Left"}, {**right, "side": "Right"}]
    assert play_hands([[]] * 20 + [seen] * 40) == []
    assert play_hands([pair(3)] * 5 + [[]] * 5 + [seen] * 40) == ["lock"]
    assert play_hands([[{**h, "side": "Left"} for h in seen]] * 40) == []


def test_not_palms_together():
    assert play_hands([pair(4)] * 60 + [[]] * 60) == []                     # руки убрали
    assert play_hands([pair(1.5)] * 60 + [[]] * 60) == []
    clap = approach(4, 0.4, .2) + [[at(PALM, 500)]] * 4 + approach(0.4, 4, .2)
    assert play_hands(clap * 5) == []                                       # хлопок отскакивает
    assert play_hands(approach(2.6, 1.9) + [[]] * 60) == []                 # сблизил и убрал
    assert play_hands(approach(2.6, 2.1) + [[at(PALM, 395)]] * 60) == []
    left, right = pair(0.8)
    rest = [{**left, "side": "Left"}, {**right, "side": "Right"}]
    assert play_hands([[]] * 5 + [rest] * 90) == []                         # лежат рядом
    near, far = at(PALM, 480, 200), at(PALM, 520, 70)
    assert play_hands([pair(4)] * 5 + [[near, far]] * 60) == []             # руки разных людей
    assert play_hands([pair(3)] * 30 + [[at(PALM, 350)]] * 60) == []        # убрали одну
    left, right = pair(3)
    assert play_hands([pair(3)] * 20 + [[left, left, right]] * 40) == []    # лишняя копия руки
    assert play_hands([pair(0.1)] * 90) == []                               # одна рука дважды
    assert play_hands(approach(4, 0.5, pose=FIST) + [pair(0.5, FIST)] * 40) == []


def test_palms_do_not_trigger_other_gestures():
    frames = approach(4, 1) + [[at(FIST, 500)]] * 30
    assert play_hands(frames, CLOSE) == ["lock"]
    single = [[at(PALM, 500)]] * 15 + [[at(FIST, 500)]] * 30
    assert play_hands(single, CLOSE) == ["close"]
    assert poses.same_pose(PALMS, PALMS) and not poses.same_pose(PALMS, PALM)
    assert not poses.Matcher([CLOSE]).needs_two_hands


def body_run(states, fps=12):
    """states: [(положение кистей или None, секунд)] от модели тела; рук модель кисти не видит."""
    m, fired, now = poses.Matcher([cmd("lock", PALMS)]), [], 0.0
    for state, seconds in states:
        for _ in range(round(seconds * fps)):
            now += 1 / fps
            if m.update(None, now, [], True, (now, state)):
                fired.append(round(now, 2))
    return fired


def test_body_model_works_harder_only_near_hands():
    import body

    def looks(result, near):
        w = body.BodyWatcher.__new__(body.BodyWatcher)      # без потока и модели
        w.wake, w.result, w.asked = threading.Event(), result, float("-inf")
        count = 0
        for i in range(60):                                 # две секунды при 30 кадрах
            w.wake.clear()
            assert w.look("image", i / 30, near) is result
            count += w.wake.is_set()
        return count
    joined = {"fingers": 0.2, "wrists": 0.4, "up": 0.3}
    assert looks(None, False) <= 15 and looks((0, {}), False) <= 15
    assert looks(None, True) >= 20 and looks((0, joined), False) >= 20


def test_palms_seen_by_body_model():
    def hands(fingers, up=0.3):
        return {"fingers": fingers, "wrists": fingers + 0.25, "up": up}
    apart, joined = hands(1.2), hands(0.15)
    assert len(body_run([(apart, 1), (joined, 2)])) == 1                  # держит: один раз
    assert body_run([({}, 1), (joined, 3)]) == []                         # поднял уже сложенными
    assert body_run([(hands(1.2, -0.1), 1), (joined, 3)]) == []           # печатал и подпёр подбородок
    assert body_run([(apart, 1), ({}, 4), (joined, 3)]) == []             # развёл давно
    assert body_run([(apart, 1), (joined, .45), (apart, 1)]) == []        # руки сошлись мимоходом
    assert len(body_run([(apart, 1), (joined, .8), (apart, 1), (joined, .8)])) == 2
    assert len(body_run([(apart, 1), (joined, .4), (None, .1), (joined, .5)])) == 1
    assert body_run([(None, .5), (joined, 3)]) == []                      # камера ещё тёмная
    assert body_run([(joined, 3)]) == []                                  # остались после хлопка
    assert body_run([(apart, .3), (joined, .17)] * 6) == []               # аплодирует
    assert body_run([(apart, 1), (hands(0.15, -0.2), 2)]) == []           # руки на столе
    assert body_run([(apart, 1), (hands(0.6), 2)]) == []
    m = poses.Matcher([cmd("lock", PALMS)])                               # модель рук видит: врозь
    assert not any(m.update(None, i / 12, pair(1.5), True, (i / 12, apart if i < 9 else joined))
                   for i in range(1, 40))


def nudge(pose, k):
    """Ладонь, у которой большой палец на долю k прижат, как в кулаке."""
    out = {key: [list(p) for p in v] for key, v in pose.items()}
    w = np.array(out["world"])
    for j in (2, 3, 4):
        w[j] += k * (w[9] - w[j])
    out["world"] = w.tolist()
    return out


def test_similar_first_poses_share_the_start():
    first, second = PALM, nudge(PALM, 0.3)
    assert poses.step_distance(first, second) < poses.MATCH
    pair_ = [cmd("a", first, FIST), cmd("b", second, VICTORY)]
    for start in (first, second, nudge(PALM, 0.15)):
        assert play(pair_, (start, .5), (FIST, .5)) == ["a"]
        assert play(pair_, (start, .5), (VICTORY, .5)) == ["b"]
    m = poses.Matcher(pair_)
    for i in range(20):
        m.update(second, i / 30)
    assert sorted(m.status["candidates"]) == [("a", 1), ("b", 1)] and m.status["shown"]


def test_hint_only_for_deliberate_pose():
    m = poses.Matcher([CLOSE])
    for i in range(9):
        m.update(PALM, i / 30)
    assert m.status["candidates"] == [("close", 1)] and not m.status["shown"]
    for i in range(9, 20):
        m.update(PALM, i / 30)
    assert m.status["shown"] and not m.status["wrong"]
    for i in range(20, 34):
        m.update(VICTORY, i / 30)
    assert m.status["wrong"]
    for i in range(34, 70):
        m.update(None, i / 30)
    assert m.status == poses.IDLE


def test_different_command_right_after_another():
    every = [CLOSE, cmd("v", PALM, VICTORY)]
    assert play(every, (PALM, .4), (FIST, .5), (PALM, .3), (VICTORY, .3)) == ["close", "v"]


def test_works_on_slow_camera():
    for fps in (8, 10, 15, 60):
        m, fired = poses.Matcher([CLOSE]), []
        for i in range(fps):
            fired.append(m.update(PALM if i < 0.4 * fps else FIST, i / fps))
        assert fired.count("close") == 1, fps


def test_moving_or_unclear_hand_does_not_start():
    m = poses.Matcher([CLOSE])
    for i in range(12):
        m.update(at(PALM, 100 + 40 * i), i / 30)        # летит: 12 ладоней в секунду
    assert m.status == poses.IDLE
    for i in range(12, 30):
        m.update(at(PALM, 540), i / 30, clean=False)
    assert m.status == poses.IDLE
    assert poses.quality(at(PALM, 500), 1280, 720) is None
    assert poses.quality(at(PALM, 10), 1280, 720) == "edge"
    assert poses.quality(at(PALM, 500, 20), 1280, 720) == "far"


def test_harmless_command_wins_over_closing():
    close = {**cmd("x", PALM, FIST), "action": {"type": "builtin", "value": "close_window"}}
    assert play([close, CLOSE], (PALM, .5), (FIST, 1)) == ["close"]
    assert play([close], (PALM, .5), (FIST, 1)) == ["x"]


def test_editor_warns_about_similar_gestures():
    other = cmd("b", nudge(PALM, 0.4), FIST)
    assert poses.conflict(other, [CLOSE])[0] is CLOSE
    assert poses.conflict(cmd("b", PALM, VICTORY), [CLOSE]) is None
    assert poses.conflict(cmd("b", PALM), [CLOSE])[0] is CLOSE
    assert poses.conflict(cmd("b", PALMS), [CLOSE]) is None


def test_owner():
    from owner import Owner
    me, friend, passer = (640, 300, 200), (1040, 300, 180), (1000, 250, 80)
    near_me, near_friend = at(PALM, 560), at(PALM, 1060)
    o = Owner()
    o.look([me], 0)
    assert o.face == me and o.area(1280) is None
    assert len(o.mine([near_me, near_friend], 1280, 0)) == 2      # один: руки где угодно
    o.look([me, passer], .2)
    assert o.mine([near_me, near_friend], 1280, .2) == [near_me]
    o.look([(645, 300, 200), (1000, 300, 320)], .4)               # кто-то наклонился ближе
    assert o.face[0] == 645 and not o.changed
    o.look([], 1)
    assert o.face                                                 # отвернулся
    o.look([], 5)
    assert o.face is None and o.changed
    o.look([me, friend], 6)
    assert o.unclear and o.mine([near_me], 1280, 6) == []
    o.mine([near_friend], 1280, 6.1)
    o.mine([near_friend], 1280, 6.5)
    assert o.face == friend and o.changed and not o.unclear
    assert o.mine([near_me, near_friend], 1280, 6.6) == [near_friend]
    hands_only = Owner()
    hands_only.look([], 0)
    assert hands_only.mine([near_me], 1280, 0) == [near_me]
    assert hands_only.mine([near_friend], 1280, 1) == []
    assert hands_only.mine([near_friend], 1280, 5) == [near_friend]


def test_hand_at_face():
    from owner import Owner
    o = Owner()
    o.look([(640, 300, 200)], 0)
    assert o.touches_face(at(PALM, 640, 120)) and not o.touches_face(at(PALM, 640, 220))
    assert not o.touches_face(at(PALM, 900, 120))


def test_camera_choice():
    from system import pick_camera
    names = ["A", "B"]
    assert pick_camera(1, "B", names) == (1, False)
    assert pick_camera(1, "A", names) == (0, False)
    assert pick_camera(1, "C", names) == (0, True)
    assert pick_camera(1, "", []) == (1, False)


def test_every_finger_combination_is_distinct():
    from itertools import combinations, product
    shapes = [fold(PALM, [f for f, on in zip((2, 3, 4, 5), bits) if on])
              for bits in product((0, 1), repeat=4)]
    assert min(poses.distance(poses.features(a), poses.features(b))
               for a, b in combinations(shapes, 2)) > poses.MATCH


def test_close_all_tabs_only_in_browser(monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "press", sent.append)
    action = {"type": "builtin", "value": "close_all_tabs"}
    monkeypatch.setattr(actions, "foreground_program", lambda: "code.exe")
    with pytest.raises(ValueError):
        actions.perform(action)
    monkeypatch.setattr(actions, "foreground_program", lambda: "chrome.exe")
    actions.perform(action)
    assert sent == ["Ctrl+Shift+W"]


def test_close_window_only_when_there_is_one(monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "press", sent.append)
    monkeypatch.setattr(actions, "foreground_program", lambda: "chrome.exe")
    for name in ("Progman", "WorkerW", "Shell_TrayWnd"):
        monkeypatch.setattr(actions.system, "window_class", lambda hwnd, name=name: name)
        for action in ({"type": "builtin", "value": "close_window"}, {"type": "keys", "value": "Alt+F4"}):
            with pytest.raises(ValueError):
                actions.perform(action)
    assert sent == []


def test_media_commands(monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "_send", sent.append)
    for value, times in (("play_pause", 1), ("volume_up", 5), ("next_track", 1)):
        sent.clear()
        actions.perform({"type": "builtin", "value": value})
        assert len(sent) == times


def test_foreground_program_is_readable():
    assert isinstance(actions.foreground_program(), str)


def test_three_steps_and_disabled():
    three = cmd("3", PALM, FIST, VICTORY)
    assert play([three], (PALM, .3), (FIST, .3), (VICTORY, .3)) == ["3"]
    assert play([three], (PALM, .3), (VICTORY, .3)) == []
    assert play([{**CLOSE, "enabled": False}], (PALM, .5), (FIST, 1)) == []


def test_all_builtin_actions_have_valid_keys():
    for action_id, (title, keys) in actions.BUILTIN.items():
        if keys is None:
            assert action_id in ("lock", "sleep", "pause")
        else:
            assert actions.key_codes(keys)
        assert actions.describe({"type": "builtin", "value": action_id}) == title


def test_key_events(monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "_send", sent.extend)
    actions.press("Ctrl+Shift+T")
    assert sent == [(0x11, 0, 0), (0x10, 0, 0), (0x54, 0, 0), (0x54, 0, 2), (0x10, 0, 2), (0x11, 0, 2)]
    sent.clear()
    actions.type_text("я\n")
    assert sent == [(0, 0x44F, 4), (0, 0x44F, 6), (0, 13, 4), (0, 13, 6)]
    assert actions.ctypes.sizeof(actions._Input) == 40


@pytest.mark.parametrize("given,opened", [
    ("youtube.com", "https://youtube.com"),
    ("youtube.com/feed?x=1", "https://youtube.com/feed?x=1"),
    ("https://a.b/c", "https://a.b/c"),
    (r'"C:\Program Files\x.exe"', r"C:\Program Files\x.exe"),
])
def test_open_target(monkeypatch, given, opened):
    got = []
    monkeypatch.setattr(actions.os, "startfile", got.append)
    actions.open_target(given)
    assert got == [opened]


def test_store(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    assert store.load_commands()[0]["name"] == "Свернуть все окна"
    store.save_commands([])
    assert store.load_commands() == []
    (tmp_path / "commands.json").write_text("{oops", encoding="utf-8")
    assert len(store.load_commands()) == 1
    assert (tmp_path / "commands.broken.json").exists()
    for i in range(8):
        store.save_commands([{"id": str(i)}])
    assert len(list((tmp_path / "backups").glob("*.json"))) == store.COPIES
    (tmp_path / "commands.json").write_text("{oops", encoding="utf-8")
    assert store.load_commands() == [{"id": "6"}] and store.notices
    assert store.load_settings() == store.DEFAULTS
    store.save_settings({"overlay": False})
    assert store.load_settings()["banners"] == "errors"
    store.save_settings({})
    assert len(store.autostart_command()) < 260


# --- хлопок ---
RATE = 48000
N = RATE // 100
T = np.arange(RATE * 2) / RATE


def count_claps(signal):
    noise = np.random.default_rng(0).normal(0, 0.002, len(signal))
    x = (signal + noise).astype(np.float32)
    detector = ClapDetector(0.2, 6.0)
    return sum(detector.process(x[i:i + N]) for i in range(0, len(x) - N + 1, N))


def decay(start, tau):
    return np.where(T >= start, np.exp(-np.clip(T - start, 0, None) / tau), 0)


def white(level):
    return np.random.default_rng(1).normal(0, level, len(T))


def clap_sound(start):
    """Удар и короткое эхо комнаты."""
    spectrum = np.fft.rfft(white(0.6))
    spectrum *= 1 / (1 + (np.fft.rfftfreq(len(T), 1 / RATE) / 5000) ** 4)     # не выше 5 кГц
    return np.fft.irfft(spectrum, len(T)) * (decay(start, 0.008) + 0.2 * decay(start, 0.05))


def test_clap_detected_at_any_block_offset():
    for ms in range(10):
        assert count_claps(clap_sound(1 + ms / 1000)) == 1, ms


def test_not_claps():
    voice = np.where(T > 1, 0.5 * np.sin(2 * np.pi * 200 * T), 0)
    thump = 0.8 * np.sin(2 * np.pi * 90 * T) * decay(1, 0.03)
    hiss = np.where(T > 1, white(0.3), 0)
    click = white(0.5) * decay(1, 0.001)
    ding = 0.8 * np.sin(2 * np.pi * 2600 * T) * decay(1, 0.03)
    applause = sum(clap_sound(0.3 + 0.07 * i) for i in range(20))
    sounds = (0 * T, voice, thump, hiss, click, ding, applause)
    assert [count_claps(s) for s in sounds] == [0] * len(sounds)


def test_double_clap():
    def count(signal):
        d = ClapDetector(0.2, 6.0, double=True)
        x = signal.astype(np.float32)
        return sum(d.process(x[i:i + N]) for i in range(0, len(x) - N + 1, N))
    assert count(clap_sound(1)) == 0
    assert count(clap_sound(0.8) + clap_sound(1.15)) == 1
    assert count(clap_sound(0.8) + clap_sound(1.0)) == 1                  # быстрый
    dry = clap_sound(0.8) * np.where(T < 0.81, 1, 0.12)                   # один из двух сухой
    assert count(dry) == 0 and count(dry + clap_sound(1.1)) == 1
    assert count(dry + np.roll(dry, round(0.3 * RATE))) == 0              # оба сухие: щелчки
    assert count(clap_sound(0.3) + clap_sound(1.5)) == 0
    assert count(clap_sound(0.8) + 0.15 * clap_sound(1.15)) == 0          # удары разной силы
    assert count(sum(clap_sound(0.3 + 0.25 * i) for i in range(6))) == 0  # стучат подряд


def test_clap_over_music():
    beat = sum(0.3 * white(0.3) * decay(0.05 + 0.25 * i, 0.03) for i in range(8))
    music = 0.12 * np.sin(2 * np.pi * 220 * T) + beat
    assert count_claps(music) == 0
    assert count_claps(music + clap_sound(1.4)) == 1


def test_models_open_from_russian_folder(tmp_path, monkeypatch):
    import models
    root = tmp_path / "Мои программы"
    (root / "mediapipe" / "modules").mkdir(parents=True)
    (root / "mediapipe" / "modules" / "a.tflite").write_bytes(b"1")
    assert models.ascii_root("C:\\Programs") == "C:\\Programs"
    # диск без коротких имён: модели копируются
    monkeypatch.setattr(models.ctypes, "create_unicode_buffer",
                        lambda n, real=ctypes.create_unicode_buffer: real("Ж" * 5, n))
    monkeypatch.setattr(models.ctypes.windll.kernel32, "GetShortPathNameW", lambda *a: 0)
    spare = models.ascii_root(str(root), str(tmp_path / "spare"))
    assert (tmp_path / "spare" / "mediapipe" / "modules" / "a.tflite").exists() and "spare" in spare


# --- язык ---
def _phrases():
    """Все русские фразы программы: (файл, фраза, обёрнута ли в tr)."""
    import ast
    import re
    russian = re.compile("[а-яё]", re.I)
    for path in sorted(store.APP_DIR.glob("*.py")):
        if path.name in ("lang.py", "test_core.py"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        wrapped, docs = set(), set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "tr":
                wrapped |= {id(c) for c in ast.walk(n.args[0])}
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                docs.add(id(n.value))
        for n in ast.walk(tree):
            if (isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs
                    and russian.search(n.value)):
                yield path.name, n.value, id(n) in wrapped


def test_every_phrase_has_english():
    import re
    late = {"Жесты", "Language / Язык"} | {shout for *_, shout in skin.CutIn.LOOKS.values()}
    for group, items in actions.GROUPS:
        late |= {group, *(title for _, title, _ in items)}
    for name, phrase, wrapped in _phrases():
        assert wrapped or phrase in late, f"{name}: «{phrase}» мимо tr()"
        assert phrase in lang.EN or phrase == "Language / Язык", f"{name}: нет перевода «{phrase}»"
    for russian, english in lang.EN.items():
        assert not re.search("[а-яё]", english, re.I), english
        assert sorted(re.findall(r"\{\d\}", russian)) == sorted(re.findall(r"\{\d\}", english)), russian


def test_names_follow_language(monkeypatch):
    auto = {"name": "Свернуть все окна", "action": {"type": "builtin", "value": "minimize_all"}}
    mine = {**auto, "name": "Начальник идёт"}
    monkeypatch.setattr(lang, "current", "en")
    assert actions.title(auto) == "Minimize all windows"
    assert actions.title(mine) == "Начальник идёт"
    assert actions.title({"name": "Открыть youtube.com",
                          "action": {"type": "open", "value": "youtube.com"}}) == "Open youtube.com"
    monkeypatch.setattr(lang, "current", "ru")
    assert actions.title({**auto, "name": "Minimize all windows"}) == "Свернуть все окна"


def test_language_choice(monkeypatch):
    monkeypatch.setattr(lang, "current", "ru")
    for code, wanted in ((0x419, "ru"), (0x43F, "ru"), (0x409, "en"), (0x407, "en")):
        monkeypatch.setattr(lang.ctypes.windll.kernel32, "GetUserDefaultUILanguage", lambda c=code: c)
        lang.choose("")
        assert lang.current == wanted
    lang.choose("ru")
    assert lang.current == "ru"
