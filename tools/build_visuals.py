#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Animated SVG drawings of the portfolio: the banner, and a hero and a diagram for each case.

Called by tools/build_pages.py; the output is deterministic. Rules every drawing follows:
- the attributes of the elements describe a complete still frame; CSS animation only adds motion and is switched on only
  when the reader has not asked for reduced motion. The first and the last keyframe equal the still frame;
- the banner and the heroes move once, for at most 5 seconds (WCAG 2.2.2); a diagram runs CYCLES times and stands in an open
  <details> block, so that the reader can hide it. Then the drawing rests on the still frame;
- no scripts, links, external fonts or images; colour is never the only signal.
"""
import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = json.loads((ROOT / "tools/theme/asrp-dark.json").read_text(encoding="utf-8"))
C = THEME["colors"]
FONT = THEME["fonts"]["sans"].replace("'", "")
ASSETS = "guide/assets"
CYCLES = 20  # about 5 minutes: the time runs from the loading of the page, also while the diagram is off screen
EASE = "cubic-bezier(.45,0,.25,1)"
# struct: what is built and stays; signal: what moves; on: text on either of them
PAL = {"dark": {"bg": C["bg"], "face": C["panel"], "hi": C["panel_hi"], "ink": C["text"], "muted": C["muted"], "line": "#6B7FA6",
                "grid": "#1B2944", "struct": C["accent"], "signal": C["implemented"], "on": C["bg"]},
       "light": {"bg": "#F8FAFD", "face": "#FFFFFF", "hi": "#E3ECF8", "ink": "#0B1220", "muted": "#45556F", "line": "#6A7C9A",
                 "grid": "#E1E8F2", "struct": "#0369A1", "signal": "#B45309", "on": "#FFFFFF"}}


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


class Drawing:
    def __init__(self, w, h, theme, seconds):
        self.w, self.h, self.p, self.seconds = w, h, PAL[theme], seconds
        self.cycles, self.smallest = 1 if seconds <= 5 else CYCLES, 24 if w == 600 else 20
        self.o, self.frames, self.rules = [], {}, {}
        self.rect(0, 0, w, h, "bg")

    def color(self, k):
        return "none" if k is None else self.p[k]

    def attrs(self, fill, stroke, sw, extra):
        s = f' stroke="{self.color(stroke)}" stroke-width="{sw}"' if stroke else ""
        return f'fill="{self.color(fill)}"{s}{" " + extra if extra else ""}/>'

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=2, extra=""):
        self.o.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" ' + self.attrs(fill, stroke, sw, extra))

    def path(self, d, stroke="ink", sw=3, fill=None, extra=""):
        self.o.append(f'<path d="{d}" ' + self.attrs(fill, stroke, sw, extra))

    def circle(self, x, y, r, fill=None, stroke=None, sw=2, extra=""):
        self.o.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" ' + self.attrs(fill, stroke, sw, extra))

    def text(self, x, y, s, size, fill="ink", bold=False, anchor="start", extra=""):
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        b = ' font-weight="700"' if bold else ""
        self.o.append(f'<text x="{num(x)}" y="{num(y)}" font-size="{max(size, self.smallest)}" fill="{self.color(fill)}"{a}{b}{" " + extra if extra else ""}>{escape(s)}</text>')

    def open(self, extra=""):
        self.o.append(f"<g {extra}>" if extra else "<g>")

    def close(self):
        self.o.append("</g>")

    def anim(self, props, ease="linear", delay=0.0):
        """Return class="..." for {css property: [(second, value), ...]}. Each list starts and ends with the still-frame value."""
        steps = {}
        for prop, points in props.items():
            if points[0][1] != points[-1][1]:
                raise ValueError(f"{prop}: the loop does not close: {points}")
            points = [(0, points[0][1]), *[p for p in points if 0 < p[0] < self.seconds], (self.seconds, points[-1][1])]
            for t, v in points:
                step = steps.setdefault(round(100 * t / self.seconds, 3), {})
                if step.setdefault(prop, v) != v:
                    raise ValueError(f"{prop}: two values at {t} s: {points}")
        body = "".join(f"{k:g}%{{{';'.join(f'{p}:{x}' for p, x in v.items())}}}" for k, v in sorted(steps.items()))
        k = self.frames.setdefault(body, f"k{len(self.frames)}")
        rule = f"animation:{k} {self.seconds}s {ease} {num(delay) + 's ' if delay else ''}{self.cycles}{' backwards' if delay else ''}"
        return f'class="{self.rules.setdefault(rule, f"a{len(self.rules)}")}"'

    def show(self, *spans, still=0):
        """Opacity of an element that is visible only within the spans (from, to, fade in, fade out)."""
        pts = [(0, still)]
        for a, b, i, o in spans:
            pts += [(a, 0), (a + i, 1), (b, 1), (b + o, 0)]
        return {"opacity": pts + [(self.seconds, still)]}

    def dot(self, d, runs, sw=20, stroke="signal", still=0, hole=0):
        """A round dot that travels along the path d in each run (from, to). Still frame: hidden, or parked at the start."""
        op, off = [(0, still)], [(0, 0)]
        for a, b in runs:
            op += [(a, 1), (b, 1), (b + .15, 0)] if still else [(a - .05, 0), (a, 1), (b, 1), (b + .15, 0)]
            off += [(a, 0), (b, -1000), (b + .2, -1000), (b + .21, 0)]
        if still:
            op.append((self.seconds - .6, 0))
        cls = self.anim({"opacity": [*op, (self.seconds, still)], "stroke-dashoffset": [*off, (self.seconds, 0)]})
        for color, width in ((stroke, sw), ("bg", hole)):
            if width:
                self.path(d, color, width, None, f'pathLength="1000" stroke-linecap="round" stroke-dasharray=".01 1100" stroke-dashoffset="0" opacity="{still}" {cls}')

    def grow(self, d, gone, start, end, sw=10, stroke="signal", extra=""):
        """A drawn line that fades out during gone (from, to) and is drawn again from start to end."""
        cls = self.anim({"opacity": [(0, 1), (gone[0], 1), (gone[1], 0), (start - .01, 0), (start, 1), (self.seconds, 1)],
                         "stroke-dashoffset": [(0, 0), (gone[1], 0), (gone[1] + .01, 1000), (start, 1000), (end, 0), (self.seconds, 0)]})
        self.path(d, stroke, sw, None, f'pathLength="1000" stroke-dasharray="1000 1000" stroke-dashoffset="0" {cls}{" " + extra if extra else ""}')

    def svg(self, title):
        css = "".join(f"@keyframes {k}{{{b}}}" for b, k in self.frames.items()) + "".join(f".{c}{{{r}}}" for r, c in self.rules.items())
        style = f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>\n"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-labelledby="t" font-family="{FONT}">\n<title id="t">{escape(title)}</title>\n{style}' + "\n".join(self.o) + "\n</svg>\n")


# --- texts -----------------------------------------------------------------------------------------------------------
ALT = {
    ("banner", "en"): "ASRP Engineering Portfolio. Software delivered by ASRP: the problem, what was built, the role of ASRP; the client is not named",
    ("banner", "ru"): "Инженерное портфолио ASRP. Проекты, реализованные ASRP: задача, решение, роль ASRP; клиент не назван",
    ("ai-agent-platform-hero", "en"): "Agent as data: an exploded drawing of an AI agent, a brief above four plates on a solid contract",
    ("ai-agent-platform-hero", "ru"): "Агент как данные: разнесённый чертёж ИИ-агента, описание над четырьмя пластинами, в основании контракт",
    ("ai-agent-platform-flow", "en"): "Diagram: one brief in plain text becomes one agent definition that feeds three channels, all within one tenant",
    ("ai-agent-platform-flow", "ru"): "Схема: одно описание обычным текстом становится одним определением агента для трёх каналов в пределах одного арендатора",
    ("cloud-telephony-platform-hero", "en"): "One problem, seen three times: one solid whose three projections are a triangle, a square and a circle",
    ("cloud-telephony-platform-hero", "ru"): "Одна задача, увиденная трижды: одно тело, три проекции которого — треугольник, квадрат и круг",
    ("cloud-telephony-platform-flow", "en"): "Diagram: voice AI reports, the backend decides, everyone available rings and one lock connects the first answer",
    ("cloud-telephony-platform-flow", "ru"): "Схема: голосовой ИИ сообщает, backend решает, звонок идёт всем свободным, одна блокировка соединяет первого ответившего",
}
DESCRIPTION = {
    ("ai-agent-platform-hero", "en"): "An agent drawn as an assembly. The operator's plain-text brief is the top sheet. Under it lie four plates: purpose, instructions, tools and "
        "knowledge. The base is the contract, the explicit definition that lets the platform treat the agent as data. In the animation the brief is "
        "written, the plates close into one block and open again.",
    ("ai-agent-platform-hero", "ru"): "Агент показан как сборка. Верхний лист — описание, которое оператор пишет обычным текстом. Под ним четыре пластины: назначение, инструкции, "
        "инструменты и знания. Основание — контракт, явное определение, благодаря которому платформа работает с агентом как с данными. В анимации "
        "описание пишется, пластины сходятся в один блок и расходятся снова.",
    ("ai-agent-platform-flow", "en"): "Left to right (top to bottom on a phone), inside the frame of one tenant; on a wide screen the edges behind it are other tenants. A brief in "
        "plain text goes to the meta-agent, which hands parts of the work to specialized sub-makers; the dashed one means that there may be others. "
        "Their results make one agent definition. The same definition feeds three channels: a website chat widget, a mail-client add-in and an "
        "autonomous email agent. In every channel work comes in (square) and a result goes out (dot). In the animation a ring carries the brief "
        "through these steps, then work and results begin to move.",
    ("ai-agent-platform-flow", "ru"): "Слева направо (на телефоне сверху вниз), внутри рамки одного арендатора; на широком экране листы за рамкой — другие арендаторы. Описание обычным "
        "текстом получает мета-агент и раздаёт части работы специализированным суб-мейкерам; пунктирный означает, что могут быть и другие. Из их "
        "результатов складывается одно определение агента. Одно и то же определение используется в трёх каналах: в чат-виджете на сайте, в надстройке "
        "почтового клиента и в автономном почтовом агенте. В каждый канал приходит задача (квадрат), а выходит результат (точка). В анимации кольцо "
        "проводит описание по этим шагам, затем начинают двигаться задачи и результаты.",
    ("cloud-telephony-platform-hero", "en"): "One solid whose three projections are a triangle, a square and a circle. Each view is correct and none is complete, just as each system owns "
        "only a part of the truth about a call. View A is the external phone system: who is on the line. View B is ring-all routing: who answered "
        "first. View C is voice AI: what the caller said. In the animation one line moves over the solid, and the three views follow it with a short "
        "delay and agree again.",
    ("cloud-telephony-platform-hero", "ru"): "Одно тело, три проекции которого — треугольник, квадрат и круг. Каждый вид верен, но ни один не полон: так и каждая система владеет лишь "
        "частью истины о звонке. Вид A — внешняя телефония: кто на линии. Вид B — ring-all маршрутизация: кто ответил первым. Вид C — голосовой ИИ: "
        "что сказал звонящий. В анимации по телу движется одна линия, а три вида повторяют её с небольшой задержкой и снова сходятся.",
    ("cloud-telephony-platform-flow", "en"): "A call goes from the caller through a menu to one decision point, where voice AI joins it over a two-way audio link. The model only reports "
        "what it understood; the backend decides where the call goes. Everyone available rings at once. One lock admits the first answer, which is "
        "connected (check mark); a later answer is hung up (cross). If nobody answers, the fallback route fires once. The drawing puts voice AI and "
        "ring-all routing on one line to save space; the case does not say that every call uses both. Four phones stand for everyone available. The "
        "external phone system is shown in section 3. In the animation a new call goes through these steps in the same order.",
    ("cloud-telephony-platform-flow", "ru"): "Звонок идёт от звонящего через меню к одной точке решения, где к нему по двусторонней аудиосвязи подключается голосовой ИИ. Модель только "
        "сообщает, что поняла; куда направить звонок, решает backend. Телефоны звонят у всех свободных одновременно. Одна блокировка пропускает "
        "первый ответ, и он соединяется (галочка); более поздний завершается (крестик). Если никто не ответил, резервный маршрут срабатывает один "
        "раз. Голосовой ИИ и ring-all маршрутизация нарисованы на одной линии ради краткости: в кейсе не сказано, что каждый звонок использует обе "
        "подсистемы. Четыре телефона обозначают всех свободных. Внешняя телефонная система показана в разделе 3. В анимации новый звонок проходит эти "
        "шаги в том же порядке.",
}


# --- banner ----------------------------------------------------------------------------------------------------------
LETTERS = ("M74 268 V130 A56 56 0 0 1 186 130 V268", "M74 186 H186", "M254 242 H320 A42 42 0 0 0 320 158 H296 A42 42 0 0 1 296 74 H362",
           "M430 268 V74 H500 A42 42 0 0 1 500 158 H430", "M482 158 L548 257", "M618 268 V74 H688 A42 42 0 0 1 688 158 H618")
# the signal: path inside the letters, seconds
TRACK = ((LETTERS[0], .2, .9), (LETTERS[2], .95, 1.6), (LETTERS[3], 1.65, 2.25), (LETTERS[4], 2.3, 2.45), ("M618 268 V74 H688 A42 42 0 0 1 730 116", 2.5, 2.95))
BANNER = {
    "en": ("Engineering portfolio", "Software delivered by ASRP.",
           (("PROBLEM", "what was missing"), ("BUILT", "what was delivered"), ("ROLE", "what ASRP did"), ("CLIENT", "not named"))),
    "ru": ("Инженерное портфолио", "Проекты, реализованные ASRP.",
           (("ЗАДАЧА", "чего не хватало"), ("РЕШЕНИЕ", "что построено"), ("РОЛЬ", "что сделала ASRP"), ("КЛИЕНТ", "не назван"))),
}


def banner(lang, theme, mobile):
    title, sub, rows = BANNER[lang]
    s = Drawing(*((600, 720) if mobile else (1200, 420)), theme, 4.8)
    s.open(f'transform="{"translate(-4 0) scale(.75)" if mobile else "translate(4 0) scale(.92)"}"')
    for y in (48, 74, 158, 242, 268):
        s.path(f"M30 {y} H770", "grid", 2)
    for x, y in ((130, 130), (320, 200), (296, 116), (500, 116), (688, 116)):
        s.circle(x, y, 70, None, "grid", 2)
    for color, sw in (("ink", 52), ("bg", 12), ("struct", 2.5)):
        for d in LETTERS:
            s.path(d, color, sw)
    for i, (d, a, b) in enumerate(TRACK):
        s.dot(d, [(a, b)], 22, still=0 if i else 1)
    s.close()
    if mobile:
        leader, x, y, w, h, hatch = "M543.5 87 H584 V398 H568", 32, 356, 536, 84, 170
        s.text(32, 284, title, 40 if lang == "en" else 38, bold=True)
        s.text(32, 330, sub, 22, "muted")
        head = "M580 392 L568 398 L580 404"
    else:
        leader, x, y, w, h, hatch = "M675.6 106.7 H750 V90 H812", 812, 48, 340, 85, 96
        s.text(48, 336, title, 54 if lang == "en" else 51, bold=True)
        s.text(48, 382, sub, 24, "muted")
        head = "M800 84 L812 90 L800 96"
    s.path(leader, "signal", 3)
    s.path(head, "signal", 3)
    yy = y + 3 * h
    s.o.append(f'<clipPath id="c"><rect x="{x + w - hatch}" y="{yy}" width="{hatch}" height="{h}"/></clipPath>')
    s.path(" ".join(f"M{x + w - 260 + j * 14} {yy + h} l{h} -{h}" for j in range(20)), "line", 3, None, 'clip-path="url(#c)"')
    for i, (label, value) in enumerate(rows):
        yy = y + i * h
        if i < 3:
            s.rect(x, yy, 8, h, "struct")
            a = 3.2 + i * .4
            s.rect(x + 8, yy, 12, h, "struct", extra='opacity="0" ' + s.anim(s.show((a, a + .35, .15, .2)), EASE))
        s.text(x + 28, yy + 34, label, 22 if mobile else 20, "muted", True)
        s.text(x + 28, yy + 67, value, 26, bold=True)
        if i:
            s.path(f"M{x} {yy} H{x + w}", "ink", 2)
    s.rect(x, y, w, 4 * h, None, "ink", 4)
    s.dot(leader, [(3, 3.2)], 16)
    return s


# --- agents: hero ----------------------------------------------------------------------------------------------------
AGENT = {
    "en": (("Agent", "as data"), ("Described in plain language.", "Held as an explicit contract."),
           ("contract", "knowledge", "tools", "instructions", "purpose"), ("plain-text", "brief")),
    "ru": (("Агент", "как данные"), ("Описан естественным языком.", "Хранится как явный контракт."),
           ("контракт", "знания", "инструменты", "инструкции", "назначение"), ("текстовое", "описание")),
}


def agent_hero(lang, theme, mobile):
    head, sub, labels, brief = AGENT[lang]
    s = Drawing(*((600, 860) if mobile else (1200, 610)), theme, 4.9)
    cx, c0, a = (190, 690, 150) if mobile else (764, 436, 174)
    hh, th, pitch = a / math.sqrt(3), 32, 60
    lx = cx + a + (18 if mobile else 28)

    def slide(k, shut, back):
        d = f"translateY({28 * k}px)"
        z = "translateY(0px)"
        return s.anim({"transform": [(0, z), (shut, z), (shut + .5, d), (back, d), (back + .5, z), (s.seconds, z)]}, EASE)

    s.path(f"M{cx} {num(c0 + hh + th)} v30", "signal", 3, None, 'stroke-dasharray="18 6 3 6"')
    for k, label in enumerate(labels):
        c, base = c0 - k * pitch, k == 0
        s.open() if base else s.open(slide(k, 1.3 + .22 * (k - 1), 3.4 + .22 * (4 - k)))
        s.path(f"M{cx - a} {c} L{cx} {num(c + hh)} V{num(c + hh + th)} L{cx - a} {c + th}Z", "ink", 3, "struct" if base else "hi")
        s.path(f"M{cx + a} {c} L{cx} {num(c + hh)} V{num(c + hh + th)} L{cx + a} {c + th}Z", "ink", 3, "struct" if base else "face")
        s.path(f"M{cx - a} {c} L{cx} {num(c - hh)} L{cx + a} {c} L{cx} {num(c + hh)}Z", "ink", 3, "struct" if base else "face")
        for side in (-1, 1):
            def on(u, v):
                return cx + side * a * (1 - u), c + hh * u + v

            def seg(u0, v0, u1, v1):
                return "M{} {} L{} {}".format(*map(num, (*on(u0, v0), *on(u1, v1))))
            if k == 4:
                s.circle(*on(.5, 16), 9, "bg", "ink", 3)
            elif k == 3:
                s.path(seg(.12, 11, .88, 11) + seg(.12, 21, .6, 21), "ink", 3)
            elif k == 2:
                for u in (.15, .32, .5, .67, .84):
                    s.circle(*on(u, 16), 5.5, "bg", "ink", 2.5)
            elif k == 1:
                s.path("".join(seg(j / 14, 3, j / 14, 29) for j in range(1, 14)), "ink", 2)
        s.path(f"M{cx + a} {c + 16} H{lx}", "line", 2)
        s.text(lx + 8, c + 24, label, 24, bold=True)
        s.close()
    c = c0 - 5 * pitch - 22
    s.open(slide(4, 2.06, 3.4))
    s.path(f"M{cx - a} {c} L{cx} {num(c - hh)} L{cx + a} {c} L{cx} {num(c + hh)}Z", "signal", 3, "bg")
    for j, u1 in enumerate((.86, .7, .82, .55, .88, .76, .4)):
        v = .14 + j * .12
        p = [num(q) for u in (.12, u1) for q in (cx + a * (u - v), c - hh + hh * (u + v))]
        t = .45 + j * .12
        s.grow("M{} {} L{} {}".format(*p), (.1, .35), t, t + .12, 4)
    s.path(f"M{cx + a} {c} H{lx}", "line", 2)
    for i, x in enumerate(brief):
        s.text(lx + 8, c - 2 + 28 * i, x, 24, "signal", True)
    s.path(f"M{cx} {num(c + hh)} V{num(c0 - 4 * pitch + hh)}", "signal", 3, None, 'stroke-dasharray="18 6 3 6"')
    s.close()
    x0, y0, size, step, y1 = (32, 84, 72, 76, 204) if mobile else (48, 190, 100, 104, 370) if lang == "en" else (48, 190, 74, 86, 340)
    for i, x in enumerate(head):
        s.text(x0, y0 + i * step, x, size, bold=True)
    for i, x in enumerate(sub):
        s.text(x0, y1 + i * 34, x, 24, "muted")
    return s


# --- agents: diagram -------------------------------------------------------------------------------------------------
def chat(s, x, y):
    s.path(f"M{x} {y} h84 v50 h-54 l-14 16 v-16 h-16Z", "ink", 4, "face")
    s.path(f"M{x + 14} {y + 18} h56 M{x + 14} {y + 33} h34", "ink", 4)


def add_in(s, x, y):
    s.rect(x, y, 84, 56, "face", "ink", 4)
    s.path(f"M{x} {y} l28 24 l28 -24", "ink", 4)
    s.rect(x + 56, y, 28, 56, "struct", "ink", 4)


def autonomous(s, x, y):
    s.rect(x, y, 84, 56, "face", "ink", 4)
    s.path(f"M{x} {y} l42 28 l42 -28", "ink", 4)
    cx, cy = x + 74, y + 56  # a badge with a loop arrow: it works by itself
    s.circle(cx, cy, 17, "bg", "ink", 3)
    s.path(f"M{cx + 5} {cy - 7} A8.6 8.6 0 1 0 {cx + 8.6} {cy + 1} M{cx - 1} {cy - 9} L{cx + 6} {cy - 7} L{cx + 3} {cy}", "ink", 3)


GLYPHS = (chat, add_in, autonomous)
FLOW = {
    "en": {"brief": ("Brief", "in plain text"), "meta": "meta-agent", "sub": "sub-makers", "def": ("One agent", "definition"), "defm": ("One agent", "definition"),
           "ch": (("Website chat widget",), ("Mail-client add-in",), ("Autonomous email agent",)), "tenant": "one tenant", "in": "work in", "out": "result out"},
    "ru": {"brief": ("Описание", "обычным текстом"), "meta": "мета-агент", "sub": "суб-мейкеры", "def": ("Одно", "определение", "агента"),
           "defm": ("Одно определение", "агента"), "ch": (("Чат-виджет", "на сайте"), ("Надстройка", "в почте"), ("Автономный", "почтовый агент")),
           "tenant": "один арендатор", "in": "задача", "out": "результат"},
}


def lane(s, i, axis, reach, outward):
    """Motion of one marker of channel i: hidden while the agent is built, then two passes, then parked again in the middle."""
    z, a, b = [f"translate{axis}({v}px)" for v in ((0, -reach, reach) if outward else (0, reach, -reach))]
    op, tr = [(0, 1), (1.2, 1), (1.6, 0)], [(0, z), (1.6, z)]
    for r in (0, 1):
        t = 8 + .5 * i + 3 * r + (1.3 if outward else 0)
        op += [(t, 0), (t + .15, 1), (t + 1.05, 1), (t + 1.2, 0)]
        tr += [(t - .02, z if r == 0 else b), (t - .01, a), (t + 1.2, b)]
    return s.anim({"opacity": [*op, (14.8, 0), (15.4, 1), (16, 1)], "transform": [*tr, (14.7, b), (14.71, z), (16, z)]})


def agent_flow(lang, theme, mobile):
    x = FLOW[lang]
    s = Drawing(*((600, 1130) if mobile else (1200, 640)), theme, 16)
    pulse = s.anim({"stroke-width": [(0, 4), (5.5, 4), (5.9, 9), (6.4, 4), (16, 4)]}, EASE)
    dash = 'stroke-dasharray="7 6"'
    if mobile:
        s.rect(16, 40, 568, 1072, "bg", "ink", 3)
        s.rect(28, 24, 222 if lang == "ru" else 152, 34, "bg")
        s.text(36, 50, x["tenant"], 24, bold=True)
        s.path("M142 200 V262 H270 M300 280 L120 340 M300 280 L240 340 M300 280 L360 340 M120 380 L300 440 M240 380 L300 440 M360 380 L300 440", "ink", 4)
        s.path("M60 84 H200 L224 108 V200 H60Z", "signal", 4, "face")
        for j, w in enumerate((112, 130, 84)):
            s.path(f"M80 {116 + j * 28} h{w}", "signal", 5)
        s.text(248, 134, x["brief"][0], 24, bold=True)
        s.text(248, 164, x["brief"][1], 22, "muted")
        s.path("M300 228 L334 262 L300 296 L266 262Z", "ink", 4, "hi")
        s.text(350, 270, x["meta"], 22)
        for i, px in enumerate((120, 240, 360)):
            s.path(f"M{px - 26} 336 v32 l26 16 l26 -16 v-32Z", "ink", 4, "face", dash if i == 2 else "")
        s.text(404, 368, x["sub"], 22)
        feeds = [f"M{a} 590 V620 L{b} 670 V702" for a, b in ((220, 110), (300, 300), (380, 490))]
        shape = "M140 440 H280 L300 456 L320 440 H460 V560 L430 590 H170 L140 560Z"
        intake, makers = "M142 200 V262 H300", [f"M300 262 L{px} 340 V380 L300 446" for px in (120, 240, 360)]
    else:
        for k in (2, 1):
            s.rect(28 + k * 10, 64 - k * 14, 1144 - k * 10, 540, "bg", "line", 2)
        s.rect(28, 64, 1134, 540, "bg", "ink", 3)
        s.rect(48, 56, 226 if lang == "ru" else 156, 26, "bg")
        s.text(60, 73, x["tenant"], 24, bold=True)
        s.path("M210 334 H300 M340 334 L430 224 M340 334 H430 M340 334 L430 444 M470 224 L560 334 M470 334 H578 M470 444 L560 334", "ink", 4)
        s.path("M60 254 H188 L212 278 V414 H60Z", "signal", 4, "face")
        for j, w in enumerate((112, 96, 118, 70, 104)):
            s.path(f"M78 {290 + j * 24} h{w}", "signal", 5)
        s.text(60, 460, x["brief"][0], 24, bold=True)
        s.text(60, 490, x["brief"][1], 22, "muted")
        s.path("M320 294 L360 334 L320 374 L280 334Z", "ink", 4, "hi")
        s.text(320, 270, x["meta"], 22, anchor="middle")
        for i, y in enumerate((224, 334, 444)):
            s.path(f"M426 {y - 24} h36 l16 24 l-16 24 h-36Z", "ink", 4, "face", dash if i == 2 else "")
        s.text(450, 516, x["sub"], 22, anchor="middle")
        feeds = [f"M770 {a} H800 L850 {b} H890" for a, b in ((284, 174), (330, 330), (384, 478))]
        shape = "M560 214 H740 L776 250 V418 L740 454 H560 V364 L580 334 L560 304Z"
        intake, makers = "M212 334 H320", [f"M320 334 L430 {y} H470 L566 334" for y in (224, 334, 444)]
    for d in feeds:
        s.path(d, "struct", 8)
    s.dot(intake, [(1.5, 3)], 22, hole=9)  # a ring: the agent being built; the filled dot means a result
    for d in makers:
        s.dot(d, [(3, 5.5)], 22, hole=9)
    s.path(shape, "ink", 4, "struct", pulse)
    lines = x["defm" if mobile else "def"]
    for i, t in enumerate(lines):
        cx, y, size = (300, 512, 28 if lang == "en" else 25) if mobile else (674, 326 if len(lines) == 2 else 306, 26 if lang == "en" else 23)
        s.text(cx, y + i * 36, t, size, "on", True, "middle")
    for d in feeds:
        s.dot(d, [(6.3, 8)], 22, hole=9)
    for i, (glyph, name) in enumerate(zip(GLYPHS, x["ch"])):
        if mobile:
            px = (110, 300, 490)[i]
            glyph(s, px - 42, 704)
            s.path(f"M{px - 14} 890 V796 M{px - 22} 806 L{px - 14} 794 L{px - 6} 806 M{px + 14} 796 V890 M{px + 6} 880 L{px + 14} 892 L{px + 22} 880", "line", 3)
            s.rect(px - 23, 834, 18, 18, "bg", "signal", 4, lane(s, i, "Y", 38, False))
            s.circle(px + 14, 843, 9, "signal", extra=lane(s, i, "Y", 38, True))
            s.circle(px, 924, 16, None, "ink", 2)
            s.text(px, 932, str(i + 1), 22, anchor="middle")
            s.text(48, 992 + i * 34, f"{i + 1}  " + " ".join(name), 22)
        else:
            y = (174, 330, 478)[i]
            glyph(s, 892, y - 28)
            for j, t in enumerate(name):
                s.text(892, y + 60 + j * 25 + (12 if i == 2 else 0), t, 21)
            s.path(f"M1140 {y - 12} H996 M1006 {y - 20} L994 {y - 12} L1006 {y - 4} M996 {y + 14} H1140 M1130 {y + 6} L1142 {y + 14} L1130 {y + 22}", "line", 3)
            s.rect(1059, y - 21, 18, 18, "bg", "signal", 4, lane(s, i, "X", 60, False))
            s.circle(1068, y + 14, 9, "signal", extra=lane(s, i, "X", 60, True))
    lx, ly, gap, size = (48, 1080, 212, 22) if mobile else (892, 98, 148, 20)
    s.rect(lx, ly, 18, 18, "bg", "signal", 4)
    s.text(lx + 26, ly + 17, x["in"], size)
    s.circle(lx + gap, ly + 9, 9, "signal")
    s.text(lx + gap + 18, ly + 17, x["out"], size)
    return s


# --- telephony: hero -------------------------------------------------------------------------------------------------
SOLID = {
    "en": (("One problem,", "seen three", "times"),
           (("A", "External phone system", "who is on the line"), ("B", "Ring-all routing", "who answered first"), ("C", "Voice AI", "what the caller said"))),
    "ru": (("Одна задача,", "увиденная", "трижды"),
           (("A", "Внешняя телефония", "кто на линии"), ("B", "Ring-all маршрутизация", "кто ответил первым"), ("C", "Голосовой ИИ", "что сказал звонящий"))),
}


def phone_hero(lang, theme, mobile):
    head, legend = SOLID[lang]
    n, lit = (12, 9) if mobile else (16, 12)
    far_end = 3 if mobile else 4
    walk = [*range(lit, far_end, -1), *range(far_end, lit)]  # there and back
    step = .38 if mobile else .29
    s = Drawing(*((600, 1100) if mobile else (1200, 640)), theme, round(step * len(walk), 2))
    cx, cy, r, far = (300, 500, 84, 214) if mobile else (868, 296, 88, 222)
    h, e = 2 * r, r + 22

    def at(x, y, z):
        return cx + (x - y) * math.cos(math.pi / 6), cy + (x + y) * .5 - (z - r)

    def line(*pts, close=False):
        return "M" + " L".join(" ".join(num(float(f"{v:.1f}")) for v in at(*p)) for p in pts) + ("Z" if close else "")
    for sheet in (((-far, -e, -22), (-far, e, -22), (-far, e, h + 22), (-far, -e, h + 22)), ((-e, -far, -22), (e, -far, -22), (e, -far, h + 22), (-e, -far, h + 22)),
                  ((-e, -e, r - far), (e, -e, r - far), (e, e, r - far), (-e, e, r - far))):
        s.path(line(*sheet, close=True), "line", 2, "face")
    s.path("".join(line(a, b) for a, b in (((0, 0, h), (-far, 0, h)), ((0, 0, h), (0, -far, h)), ((r, 0, 0), (r, 0, r - far)), ((-r, 0, 0), (-r, 0, r - far)),
                                           ((0, -r, 0), (-far, -r, 0)), ((0, r, 0), (-far, r, 0)), ((r, 0, 0), (r, -far, 0)), ((r, 0, h), (r, -far, h)))),
           "line", 1.5, None, 'stroke-dasharray="6 6"')

    def ring(z):
        return line(*((r * math.cos(i * math.pi / 24), r * math.sin(i * math.pi / 24), z) for i in range(48)), close=True)
    s.path(line((-far, -r, 0), (-far, r, 0), (-far, 0, h), close=True), "struct", 4, "hi")
    s.path(line((-r, -far, 0), (r, -far, 0), (r, -far, h), (-r, -far, h), close=True), "struct", 4, "hi")
    s.path(ring(r - far), "struct", 4, "hi")
    s.path(ring(0), "ink", 3, "face")
    cut = []
    for i in range(n + 1):
        x = -r * math.cos(math.pi * i / n)
        cut.append((x, math.sqrt(max(0, r * r - x * x))))
    s.path("".join(line((x, -y, 0), (x, 0, h), (x, y, 0)) for x, y in cut), "ink", 1.8)
    for i, (x, y) in enumerate(cut):
        still, pts = int(i == lit), []
        for k in (k for k, v in enumerate(walk) if v == i):
            if k:
                pts += [(k * step - .05, 0), (k * step + .05, 1)]
            pts += [(k * step + step - .05, 1), (k * step + step + .05, 0)]
        pts = [(0, still), *pts, *([(s.seconds - .05, 0)] if still else []), (s.seconds, still)]
        solid, views = (s.anim({"opacity": pts}, delay=d) for d in (0.0, .24))
        s.path(line((x, -y, 0), (x, 0, h), (x, y, 0)), "signal", 5, None, f'opacity="{still}" {solid}')
        s.path(line((x, -y, r - far), (x, y, r - far)) + line((x, -far, 0), (x, -far, h)) + line((-far, -y, 0), (-far, 0, h), (-far, y, 0)), "signal", 5, None,
               f'opacity="{still}" {views}')
    s.path(line((-r, 0, h), (r, 0, h)), "ink", 7)
    for letter, p, dx, dy, anchor in (("A", (-far, e, -22), 2, 36, "start"), ("B", (e, -far, -22), -2, 36, "end"), ("C", (-e, e, r - far), -10, 10, "end")):
        px, py = at(*p)
        s.text(round(px + dx), round(py + dy), letter, 30, "struct", True, anchor)
    x0, x1, wy = (32, 568, 868) if mobile else (48, 560, 356)
    bars = []
    for j in range((x1 - x0) // 9):
        a = 3 + 17 * abs(math.sin(j * .37) * math.sin(j * .11 + .4))
        bars.append(f"M{x0 + j * 9} {wy - a:.1f} V{wy + a:.1f}")
    s.path("".join(bars), "signal", 3)
    size = (54 if lang == "en" else 52) if mobile else (64 if lang == "en" else 62)
    for i, t in enumerate(head):
        s.text(x0, (76 if mobile else 104) + i * (60 if mobile else 74), t, size, bold=True)
    for i, (k, a, b) in enumerate(legend):
        y = (930 if mobile else 416) + i * 66
        s.circle(x0 + 22, y, 22, None, "struct", 3)
        s.text(x0 + 22, y + 9, k, 24, "struct", True, "middle")
        s.text(x0 + 62, y - 3, a, 24, bold=True)
        s.text(x0 + 62, y + 25, b, 22, "muted")
    return s


# --- telephony: diagram ----------------------------------------------------------------------------------------------
CALL = {
    "en": {"caller": "caller", "menu": "menu", "ai": ("Voice AI", "reports"), "be": ("Backend", "decides"), "ring": ("everyone", "available rings"), "lock": ("one lock",),
           "won": "connected", "late": "hung up", "none": ("no answer:", "fallback, once")},
    "ru": {"caller": "звонящий", "menu": "меню", "ai": ("Голосовой ИИ", "сообщает"), "be": ("Backend", "решает"), "ring": ("звонок всем", "свободным"),
           "lock": ("одна", "блокировка"), "won": "соединён", "late": "завершён", "none": ("нет ответа:", "резерв, один раз")},
}
GONE = (2, 2.6)


def handset(s, x, y):
    s.open(f'transform="translate({x} {y + 2}) rotate(-40)"')
    s.path("M-20 2 C-20 -15 20 -15 20 2", "ink", 9)
    s.path("M-29 -1 h17 v13 q0 3 -3 3 h-11 q-3 0 -3 -3Z M12 -1 h17 v13 q0 3 -3 3 h-11 q-3 0 -3 -3Z", None, 0, "ink")
    s.close()


def keypad(s, x, y):
    s.rect(x - 34, y - 34, 68, 68, "bg", "ink", 4)
    for i in range(9):
        s.circle(x - 16 + i % 3 * 16, y - 16 + i // 3 * 16, 4.5, "ink")


def voice(s, x, y, w, h):
    s.rect(x, y, w, h, "face", "struct", 4)
    bars = []
    for j in range(11):
        a = 6 + 22 * abs(math.sin(j * .7 + .5))
        bars.append(f"M{num(x + w / 2 - 50 + j * 10)} {y + h / 2 - a:.0f} V{y + h / 2 + a:.0f}")
    s.path("".join(bars), "struct", 4)


def back(s, start, still=1):
    """Still-frame parts of the resolved call: they leave when a new call starts and return at start."""
    return s.anim({"opacity": [(0, still), (GONE[0], still), (GONE[1], 0), (start, 0), (start + .4, still), (16, still)]}, EASE)


def lock(s, x, y):
    up = s.anim({"transform": [(0, "translateY(0px)"), (2, "translateY(0px)"), (2.6, "translateY(-12px)"), (12.4, "translateY(-12px)"),
                               (12.7, "translateY(0px)"), (16, "translateY(0px)")]}, EASE)
    s.path(f"M{x - 20} {y - 10} V{y - 42} a20 20 0 0 1 40 0 V{y - 20}", "ink", 6, None, up)  # one leg is longer: open, it stays in the body
    s.rect(x - 34, y - 26, 68, 60, "signal", "ink", 4)
    s.circle(x, y, 7, "on")
    s.path(f"M{x} {y} V{y + 16}", "on", 5)


def phones(s, spots, tick, cross):
    beats = s.anim(s.show((9.6, 10.1, .1, .4), (10.6, 11.1, .1, .4)))
    for i, (x, y) in enumerate(spots):
        s.circle(x, y, 40, "bg", "ink", 3)
        if i == 1:
            s.circle(x, y, 40, None, "signal", 7, back(s, 12.9))
        handset(s, x, y - 1)
        arcs = " ".join(f"M{num(x + q * math.cos(a))} {num(y - q * math.sin(a))} A{q} {q} 0 0 1 {num(x + q * math.cos(b))} {num(y - q * math.sin(b))}"
                        for q in (50, 60) for a, b in ((math.radians(70), math.radians(25)), (math.radians(155), math.radians(110))))
        s.path(arcs, "signal", 4, None, f'opacity="0" {beats}')
    s.path(tick, "signal", 6, None, back(s, 13.4))
    s.path(cross, "muted", 5, None, back(s, 13))


def phone_flow(lang, theme, mobile):
    x = CALL[lang]
    s = Drawing(*((600, 1060) if mobile else (1200, 640)), theme, 16)
    dash, rare = 'stroke-dasharray="8 8"', 'stroke-dasharray="20 7"'  # a leg that was not used; the fallback route
    if mobile:
        spots = [(px, 920) for px in (80, 226, 372, 520)]
        legs = [f"M300 734 V780 L{px} 820 V880" for px, _ in spots]
        parts = ("M150 100 V350", "M150 350 V480", "M150 600 V700 H266")
        s.path(" ".join(parts), "line", 3)
        s.path(" ".join(legs), "line", 3, None, dash)
        audio, report = ("M164 344 H330", "M330 356 H164"), "M405 408 V540 H214"
        s.path("M234 532 L222 540 L234 548", "struct", 3)
        s.path("M334 700 H556", "muted", 3, None, rare)
        s.path("M548 692 L560 700 L548 708", "muted", 3)
        tick, cross = "M212 986 l10 11 l20 -24", "M510 974 l20 20 m0 -20 l-20 20"
        switch, exits, lit = "M150 480 V540", "M150 540 L124 574 M150 540 L176 574", "M150 480 V540 L176 574 V600"
        late = "M520 880 V820 L350 789"
    else:
        spots = [(984, y) for y in (110, 235, 360, 485)]
        legs = [f"M834 360 L884 {y} H944" for _, y in spots]
        parts = ("M96 360 H370", "M370 360 H510", "M630 360 H766")
        s.path(" ".join(parts), "line", 3)
        s.path(" ".join(legs), "line", 3, None, dash)
        s.path("M800 396 V552", "muted", 3, None, rare)
        s.path("M792 544 L800 556 L808 544", "muted", 3)
        audio, report = ("M364 346 V190", "M376 190 V346"), "M440 133 H570 V304"
        s.path("M562 286 L570 298 L578 286", "struct", 3)
        tick, cross = "M1038 235 l10 11 l20 -24", "M1042 463 l20 20 m0 -20 l-20 20"
        switch, exits, lit = "M510 360 H570", "M570 360 L604 334 M570 360 L604 386", "M510 360 H570 L604 334"
        late = "M944 485 H884 L852 405"
    s.grow(parts[0], GONE, 2.7, 4.6)
    s.grow(parts[1], GONE, 8.2, 8.5)
    s.grow(parts[2], GONE, 8.8, 9.6)
    s.grow(legs[1], GONE, 12.7, 13.3)
    for d in audio:
        s.path(d, "struct", 3)
    s.path(report.replace("H214", "H222").replace("V304", "V298"), "struct", 3, None, 'stroke-dasharray="4 7"')
    bx, by = (150, 540) if mobile else (570, 360)
    s.rect(bx - 60, by - 60, 120, 120, "face", "ink", 6)
    s.path(switch + " " + exits, "ink", 5)
    s.grow(lit.removesuffix(" V600"), GONE, 8.4, 8.8, 8)
    if mobile:
        s.circle(150, 84, 44, "bg", "ink", 4)
        handset(s, 150, 83)
        keypad(s, 150, 210)
        s.circle(150, 350, 13, "bg", "ink", 4)
        voice(s, 330, 292, 150, 116)
        lock(s, 300, 700)
        for px, py, t, size, fill, bold in ((212, 92, x["caller"], 24, "ink", True), (212, 218, x["menu"], 24, "ink", True), (330, 276, x["ai"][0], 24, "ink", True),
                                            (422, 470, x["ai"][1], 22, "struct", False), (230, 584, " ".join(x["be"]), 24, "ink", True),
                                            (350, 676, " ".join(x["lock"]), 24, "ink", True), (350, 734, x["none"][0], 22, "muted", False),
                                            (350, 762, x["none"][1], 22, "muted", False), (24, 752, x["ring"][0], 22, "ink", False),
                                            (24, 780, x["ring"][1], 22, "ink", False)):
            s.text(px, py, t, size, fill, bold)
    else:
        s.circle(84, 360, 44, "bg", "ink", 4)
        handset(s, 84, 359)
        keypad(s, 230, 360)
        s.circle(370, 360, 13, "bg", "ink", 4)
        voice(s, 300, 76, 140, 114)
        lock(s, 800, 360)
        for px, py, t, size, fill, bold, anchor in (
                (84, 436, x["caller"], 22, "ink", False, "middle"), (230, 436, x["menu"], 22, "ink", False, "middle"), (300, 60, x["ai"][0], 24, "ink", True, "start"),
                (456, 118, x["ai"][1], 22, "struct", False, "start"), (570, 454, x["be"][0], 24, "ink", True, "middle"),
                (570, 482, x["be"][1], 22, "muted", False, "middle"), *((788, 426 + 26 * i, t, 22, "ink", True, "end") for i, t in enumerate(x["lock"])), (1160, 34, " ".join(x["ring"]), 22, "ink", False, "end"),
                (818, 560, x["none"][0], 22, "muted", False, "start"), (818, 588, x["none"][1], 22, "muted", False, "start")):
            s.text(px, py, t, size, fill, bold, anchor)
    phones(s, spots, tick, cross)
    (wx, wy, wa), (hx, hy, ha) = ((226, 1026, "middle"), (520, 1026, "middle")) if mobile else ((1038, 279, "start"), (1038, 519, "start"))
    s.text(wx, wy, x["won"], 22, bold=True, anchor=wa, extra=back(s, 13.4))
    s.text(hx, hy, x["late"], 22, "muted", anchor=ha, extra=back(s, 13))
    for d, runs in zip(audio, ([(4.6, 5.6), (5.9, 6.9)], [(5.1, 6.1), (6.4, 7.1)])):
        s.dot(d, runs, 11)
    s.dot(report, [(7.2, 8.2)], 16)
    s.dot("M226 880 V820 L300 780 V734" if mobile else "M944 235 H884 L834 360", [(11.6, 12.4)], 18)
    s.dot(late, [(11.8, 12.9)], 18)
    return s


DRAWINGS = {"banner": banner, "ai-agent-platform-hero": agent_hero, "ai-agent-platform-flow": agent_flow,
            "cloud-telephony-platform-hero": phone_hero, "cloud-telephony-platform-flow": phone_flow}


def outputs():
    return {f"{ASSETS}/{name}{'-mobile' if mob else ''}-{theme}.{lang}.svg": draw(lang, theme, mob).svg(ALT[name, lang])
            for name, draw in DRAWINGS.items() for lang in ("en", "ru") for theme in PAL for mob in (False, True)}


def picture(name, lang, up="", alt=None):
    """Narrow drawings are for windows up to the given width. Measured on GitHub: beside the side column of the root page the text
    is 638 px wide in a window of 1000 px and 658 px in one of 1100 px; a case page has 702 px in a window of 800 px."""
    narrow = "(max-width: 767px)" if up else "(max-width: 1099px)"
    b = f"{up}{ASSETS}/{name}"
    return (f'<picture>\n<source media="{narrow} and (prefers-color-scheme: light)" srcset="{b}-mobile-light.{lang}.svg">\n'
            f'<source media="{narrow}" srcset="{b}-mobile-dark.{lang}.svg">\n'
            f'<source media="(prefers-color-scheme: light)" srcset="{b}-light.{lang}.svg">\n'
            f'<img src="{b}-dark.{lang}.svg" width="100%" alt="{escape(alt or ALT[name, lang])}">\n</picture>')


LABELS = {"en": ("Animated diagram (close this block to hide the motion)", "Figure description"),
          "ru": ("Анимированная схема (сверните блок, чтобы скрыть движение)", "Описание рисунка")}


def figure(name, lang, up=""):
    moving, label = LABELS[lang]
    image = picture(name, lang, up)
    if name.endswith("-flow"):  # longer than 5 seconds: the reader must be able to hide it (WCAG 2.2.2)
        image = f"<details open><summary>{moving}</summary>\n\n{image}\n\n</details>"
    return f"{image}\n\n<details><summary>{label}</summary>\n\n{DESCRIPTION[name, lang]}\n\n</details>"
