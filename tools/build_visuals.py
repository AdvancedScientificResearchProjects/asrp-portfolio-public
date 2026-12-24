#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Animated SVG drawings of the portfolio: the banner, and a hero and a diagram for each case.

Called by tools/build_pages.py; the output is deterministic. One system: the banner and the diagrams are live data (strands of an
agent, tracks of a call), the heroes are stylised screens in the same colours. Rules every drawing follows:
- the attributes of the elements describe a complete still frame; CSS animation only adds motion and is switched on only when the
  reader has not asked for reduced motion. The last keyframe equals the still frame;
- the banner and the heroes move once, for at most 5 seconds (WCAG 2.2.2); a diagram runs CYCLES times and stands in an open
  <details> block, so that the reader can hide it. Then the drawing rests on the still frame;
- no scripts, external links, fonts or images: text is drawn as outlines (tools/theme/type.json), its words are in ALT and
  DESCRIPTION. Colour is never the only signal;
- the screens are drawn from the text of a case. They are not screenshots.
"""
import json
import math
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / "tools/theme/asrp-dark.json").read_text(encoding="utf-8"))["colors"]
TYPE = json.loads((ROOT / "tools/theme/type.json").read_text(encoding="utf-8"))
ASSETS = "guide/assets"
CYCLES = 20  # 4 to 6 minutes: the time runs from the loading of the page, also while the diagram is off screen
EASE = "cubic-bezier(.45,0,.25,1)"
# amb, cya, vio, grn: the four parts of an agent; in a call amb is the call itself, cya is voice AI; on the screens grn is "done"
PAL = {"dark": {"bg": C["bg"], "bg2": C["bg2"], "panel": C["panel"], "hi": "#1C2C4E", "edge": C["border"], "ink": C["text"], "muted": C["muted"],
                "line": "#6B7FA6", "brand": C["accent2"], "amb": C["implemented"], "cya": C["accent"], "vio": "#A78BFA", "grn": C["verified"], "on": C["bg"]},
       "light": {"bg": "#F8FAFD", "bg2": "#EDF2FA", "panel": "#FFFFFF", "hi": "#E3ECF8", "edge": "#BCC9DD", "ink": "#0B1220", "muted": "#45556F",
                 "line": "#6A7C9A", "brand": "#4F46E5", "amb": "#A84B07", "cya": "#0369A1", "vio": "#6D28D9", "grn": "#047857", "on": "#FFFFFF"}}
FOUR = ("amb", "cya", "vio", "grn")


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


class Drawing:
    def __init__(self, w, h, theme, seconds, cycles=1, flat=False):
        self.w, self.h, self.p, self.seconds, self.cycles = w, h, PAL[theme], seconds, cycles
        self.smallest = 24 if w == 600 else 23
        self.o, self.frames, self.rules, self.glyphs = [], {}, {}, {}
        self.o.append(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" fill="{self.p["bg"] if flat else "url(#bg)"}" stroke="{self.p["edge"]}" stroke-width="2"/>')

    # shapes; colours are names from PAL
    def attrs(self, fill, stroke, sw, extra):
        s = f' stroke="{self.p[stroke]}" stroke-width="{sw}"' if stroke else ""
        return f'fill="{self.p[fill] if fill else "none"}"{s}{" " + extra if extra else ""}/>'

    def rect(self, x, y, w, h, fill=None, r=0, stroke=None, sw=2, extra=""):
        rx = f' rx="{r}"' if r else ""
        self.o.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"{rx} ' + self.attrs(fill, stroke, sw, extra))

    def path(self, d, stroke="ink", sw=3, fill=None, extra=""):
        self.o.append(f'<path d="{d}" ' + self.attrs(fill, stroke, sw, extra))

    def circle(self, x, y, r, fill=None, stroke=None, sw=2, extra=""):
        self.o.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" ' + self.attrs(fill, stroke, sw, extra))

    def open(self, extra=""):
        self.o.append(f"<g {extra}>" if extra else "<g>")

    def close(self):
        self.o.append("</g>")

    # text as outlines
    def width(self, s, size, weight=400, track=0):
        t = TYPE["weights"][str(weight)]
        return (sum(t["glyphs"][c][0] for c in s) + sum(t["kern"].get(s[i:i + 2], 0) for i in range(len(s)))) * size / TYPE["upem"] + track * len(s)

    def text(self, x, y, s, size, fill="ink", weight=400, anchor="start", extra="", track=0, fit=None):
        """Draw one line; with fit it is made smaller to keep to that width. Returns the right edge."""
        while fit and self.width(s, size, weight, track) > fit:
            size -= 1
        w = self.width(s, size, weight, track)
        x = x - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
        if size < self.smallest or x < 20 or x + w > self.w - 20:
            raise ValueError(f"{s!r}: size {size}, {x:.0f}..{x + w:.0f} of {self.w}")
        k, t, at, out = size / TYPE["upem"], TYPE["weights"][str(weight)], 0, []
        for i, c in enumerate(s):
            if t["glyphs"][c][1]:
                out.append(f'<use href="#{self.glyphs.setdefault((weight, c), f"g{len(self.glyphs)}")}" x="{round(at)}"/>')
            at += t["glyphs"][c][0] + t["kern"].get(s[i:i + 2], 0) + track / k
        body = f'<g transform="translate({num(float(x))} {num(float(y))}) scale({k:.4f} {-k:.4f})" fill="{self.p[fill]}">{"".join(out)}</g>'
        self.o.append(f"<g {extra}>{body}</g>" if extra else body)
        return x + w

    # motion
    def anim(self, points, ease="linear"):
        """class="..." for [(second, "css"[, easing towards the next point]), ...]; the last point is the still frame."""
        pts = [(0, points[0][1])] * (points[0][0] > 0) + list(points)
        if pts[-1][0] < self.seconds:
            pts.append((self.seconds, pts[-1][1]))
        body = "".join(f"{100 * p[0] / self.seconds:.5g}%{{{p[1]}{';animation-timing-function:' + p[2] if len(p) > 2 else ''}}}" for p in pts)
        k = self.frames.setdefault(body, f"k{len(self.frames)}")
        rule = f"animation:{k} {self.seconds}s {ease} {self.cycles} both"
        return f'class="{self.rules.setdefault(rule, f"a{len(self.rules)}")}"'

    def fade(self, start, last=.3, rise=0):
        a = f"opacity:0;transform:translate(0px,{rise}px)" if rise else "opacity:0"
        b = "opacity:1;transform:translate(0px,0px)" if rise else "opacity:1"
        return self.anim([(0, a), (start, a, EASE), (start + last, b)])

    def grow(self, start, end, ease=EASE):
        """A stroke that draws itself."""
        a = "stroke-dashoffset:101"
        return ('pathLength="100" stroke-dasharray="100 300" stroke-dashoffset="0" '
                + self.anim([(0, a), (start, a, ease), (end, "stroke-dashoffset:0")]))

    def shake(self, start, end):
        p, t = [(0, "transform:rotate(0deg)")], start
        while t + .4 <= end:
            p += [(t, "transform:rotate(0deg)")] + [(t + .1 * i, f"transform:rotate({a}deg)") for i, a in ((1, -14), (2, 14), (3, -14), (4, 0))]
            t += .5
        return self.anim(p)

    def svg(self, title):
        css = "".join(f"@keyframes {k}{{{b}}}" for b, k in self.frames.items()) + "".join(f".{c}{{{r}}}" for r, c in self.rules.items())
        defs = (f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{self.p["bg"]}"/><stop offset="1" stop-color="{self.p["bg2"]}"/></linearGradient>'
                + f'<clipPath id="all"><rect x="2" y="2" width="{self.w - 4}" height="{self.h - 4}" rx="19"/></clipPath>'
                + "".join(f'<path id="{g}" d="{TYPE["weights"][str(w)]["glyphs"][c][1]}"/>' for (w, c), g in self.glyphs.items()))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t">\n'
                f'<title id="t">{escape(title)}</title>\n<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>\n<defs>{defs}</defs>\n'
                + "\n".join(self.o) + "\n</svg>\n")


# --- texts -----------------------------------------------------------------------------------------------------------
ALT = {
    ("banner", "en"): "ASRP Engineering Portfolio. AI-agent platform: words become an agent. Cloud telephony: everyone rings, one is connected",
    ("banner", "ru"): "Инженерное портфолио ASRP. Платформа ИИ-агентов: слова становятся агентом. Облачная телефония: звонят всем, соединён один",
    ("ai-agent-platform-hero", "en"): "Stylised screens, not screenshots: a task in prose, the agent definition made from it, the agent in three channels",
    ("ai-agent-platform-hero", "ru"): "Стилизованные экраны, не снимки: задача прозой, определение агента из неё и этот агент в трёх каналах",
    ("ai-agent-platform-flow", "en"): "Diagram: a meta-agent and sub-makers turn a brief into one agent definition that feeds three channels of one tenant",
    ("ai-agent-platform-flow", "ru"): "Схема: мета-агент и суб-мейкеры превращают описание в одно определение агента для трёх каналов одного арендатора",
    ("cloud-telephony-platform-hero", "en"): "Stylised screens, not screenshots. One problem seen three times: who is on the line, who answered first, what was said",
    ("cloud-telephony-platform-hero", "ru"): "Стилизованные экраны, не снимки. Одна задача, увиденная трижды: кто на линии, кто ответил первым, что сказано",
    ("cloud-telephony-platform-flow", "en"): "Diagram of one call in time: voice AI reports, the backend decides, all ring, one lock connects the first answer",
    ("cloud-telephony-platform-flow", "ru"): "Схема звонка во времени: голосовой ИИ сообщает, backend решает, звонят всем, одна блокировка соединяет первого",
}
DESCRIPTION = {
    ("ai-agent-platform-hero", "en"): "Stylised screens drawn from the text of this page; they are not screenshots, and the sample brief is made up of the tasks named here. In the agent "
        "builder a brief in plain language stands on the left; on the right is the agent definition with its four parts: purpose, instructions, tools and "
        "knowledge. Beside it the same agent works in three channels: a website chat, an add-in in the mail client and an email agent with no human in the "
        "loop: email received, type determined, case opened. In the animation the brief appears line by line, then the four parts, then the channels.",
    ("ai-agent-platform-hero", "ru"): "Стилизованные экраны нарисованы по тексту этой страницы; это не снимки экрана, а пример описания составлен из названных здесь задач. В "
        "конструкторе агента слева описание обычным языком, справа определение агента из четырёх частей: назначение, инструкции, инструменты и знания. Рядом "
        "тот же агент работает в трёх каналах: в чате на сайте, в надстройке почтового клиента и как почтовый агент без человека в цикле: письмо "
        "получено, тип определён, кейс заведён. В анимации описание появляется построчно, затем четыре части, затем каналы.",
    ("ai-agent-platform-flow", "en"): "Left to right (top to bottom on a phone), inside the frame of one tenant. A brief in plain words goes to the meta-agent. The meta-agent decomposes it "
        "and hands parts of the work to specialized sub-makers, drawn as circles on the strands; their number here is not a claim. The results make one agent "
        "definition with four parts: purpose, instructions, tools and knowledge. The same definition, all four parts of it, feeds three channels: a website "
        "chat, a mail-client add-in and an autonomous email agent. In the animation the strands grow in this order.",
    ("ai-agent-platform-flow", "ru"): "Слева направо (на телефоне сверху вниз), внутри рамки одного арендатора. Описание обычными словами получает мета-агент. Он разбирает его и раздаёт "
        "части работы специализированным суб-мейкерам, они показаны кружками на нитях; их число на рисунке ничего не означает. Из результатов складывается "
        "одно определение агента из четырёх частей: назначение, инструкции, инструменты и знания. Одно и то же определение, все четыре части, получают три "
        "канала: чат на сайте, надстройка в почтовом клиенте и автономный почтовый агент. В анимации нити вырастают в этом порядке.",
    ("cloud-telephony-platform-hero", "en"): "Stylised screens drawn from the text of this page; they are not screenshots. Three screens show one problem seen three times: each system owns only a "
        "part of the truth about a call. External phone system: who is available, on a call or logged out, with a local mirror that is reconciled. Ring-all routing: everyone "
        "available rings and the first to answer is connected. Voice AI: what the caller said becomes a structured result. In the animation the three "
        "screens reach their results one after another.",
    ("cloud-telephony-platform-hero", "ru"): "Стилизованные экраны нарисованы по тексту этой страницы; это не снимки экрана. Три экрана показывают одну задачу, увиденную трижды: каждая система "
        "владеет только частью истины о звонке. Внешняя телефония: кто свободен, на линии или вышел, с местным зеркалом, которое сверяется. Ring-all маршрутизация: звонят всем "
        "свободным, соединён ответивший первым. Голосовой ИИ: сказанное звонящим становится структурированным результатом. В анимации три экрана по "
        "очереди приходят к своему итогу.",
    ("cloud-telephony-platform-flow", "en"): "One call on tracks of time, left to right (top to bottom on a phone). The caller passes the menu; then voice AI joins the call over two-way audio. The "
        "model only reports what it understood; the backend decides where the call goes. Everyone available rings at once. One lock admits the first answer, "
        "which is connected; an answer that comes milliseconds later is hung up (cross). The drawing puts voice AI and ring-all routing on one line to save "
        "space; the case does not say that every call uses both. Four tracks stand for everyone available. The external phone system is shown in section 3. "
        "In the animation a marker moves along the call, uncovers it and slows down at the race.",
    ("cloud-telephony-platform-flow", "ru"): "Один звонок на дорожках времени, слева направо (на телефоне сверху вниз). Звонящий проходит меню, затем к звонку по двусторонней аудиосвязи "
        "подключается голосовой ИИ. Модель только сообщает, что поняла; куда направить звонок, решает backend. Телефоны звонят у всех свободных одновременно. "
        "Одна блокировка пропускает первый ответ, и он соединяется; ответ на миллисекунды позже завершается (крестик). Голосовой ИИ и ring-all маршрутизация "
        "нарисованы на одной линии ради краткости: в кейсе не сказано, что каждый звонок использует обе подсистемы. Четыре дорожки обозначают всех "
        "свободных. Внешняя телефонная система показана в разделе 3. В анимации отметка движется вдоль звонка, открывает его и замедляется в момент гонки.",
}
PARTS = {"en": ("purpose", "instructions", "tools", "knowledge"), "ru": ("назначение", "инструкции", "инструменты", "знания")}
BRIEF = {"en": (("Answer", "site visitors."), ("Sort", "incoming email."), ("Use", "the tools."), ("Rely on", "the documents.")),
         "ru": (("Отвечай", "посетителям сайта."), ("Сортируй", "входящую почту."), ("Пользуйся", "инструментами."), ("Опирайся", "на документы."))}
CHANNELS = {"en": (("Chat", "on the site"), ("Add-in", "in the mailbox"), ("Agent", "for email")),
            "ru": (("Чат", "на сайте"), ("Надстройка", "в почте"), ("Агент", "для почты"))}


# --- shared parts ----------------------------------------------------------------------------------------------------
def wave(a, b, at, amp, step=8, seed=1.0, quiet=(), upright=False):
    """Bars of a voice from a to b; quiet: spans in which nobody speaks. Upright: the time runs down."""
    d, t = [], a
    while t <= b:
        v = abs(math.sin(t * .071 * seed) * .6 + math.sin(t * .19 + seed) * .4) * amp + 3
        if any(p <= t <= q for p, q in quiet):
            v = 2
        d.append(f"M{num(at - v)} {num(t)}H{num(at + v)}" if upright else f"M{num(t)} {num(at - v)}V{num(at + v)}")
        t += step
    return "".join(d)


ROUND = 'stroke-linecap="round"'


def tick(s, x, y, r, fill, extra=""):
    s.open(extra)
    s.circle(x, y, r, fill)
    s.path(f"M{num(x - r * .42)} {num(y + r * .05)}l{num(r * .32)} {num(r * .36)}l{num(r * .56)} {num(-r * .7)}", "on", max(2.4, r * .22), None, ROUND + ' stroke-linejoin="round"')
    s.close()


def receiver(s, x, y, fill, extra="", k=1.15):
    s.open(f'transform="translate({num(x)} {num(y)}) scale({k})"')
    s.path("M-15 -4C-15 -13 15 -13 15 -4V2C15 4 14 5 12 5H8C6 5 5 4 5 2V-2C2 -3.4 -2 -3.4 -5 -2V2C-5 4 -6 5 -8 5H-12C-14 5 -15 4 -15 2Z", None, 0, fill, extra)
    s.close()


def person(s, x, y, back="hi"):
    s.circle(x, y, 21, back)
    s.circle(x, y - 6, 7, "muted")
    s.path(f"M{num(x - 12)} {num(y + 13)}a12 10 0 0 1 24 0z", None, 0, "muted")


def bars(s, x, y, widths, fill="muted", h=8, step=20):
    for i, w in enumerate(widths):
        s.rect(x, y + i * step, w, h, fill, h / 2)


def lock(s, x, y):
    s.rect(x - 21, y - 16, 42, 34, "amb", 5)
    s.path(f"M{num(x - 12)} {num(y - 16)}v-9a12 12 0 0 1 24 0v9", "amb", 5)


# --- banner ----------------------------------------------------------------------------------------------------------
BANNER = {
    "en": {"name": ("ADVANCED SCIENTIFIC", "RESEARCH PROJECTS · ASRP"), "mark": "ASRP", "title": ("Engineering", "portfolio"), "pills": ("cases: {n}", "clients not named"),
           "agents": ("AI-agent platform", "Describe it, get an agent"), "words": ("answer", "sort", "use", "rely on"), "to": ("website chat", "mail add-in", "email agent"),
           "calls": ("Cloud telephony", "All ring, one is connected"), "win": ("connected", "answered first")},
    "ru": {"name": ("ПЕРСПЕКТИВНЫЕ НАУЧНО-", "ИССЛЕДОВАТЕЛЬСКИЕ РАЗРАБОТКИ"), "mark": "ПНИР", "title": ("Инженерное", "портфолио"), "pills": ("кейсов: {n}", "клиенты не названы"),
           "agents": ("Платформа ИИ-агентов", "Опиши словами — получи агента"), "words": ("отвечай", "сортируй", "пользуйся", "опирайся"),
           "to": ("чат на сайте", "надстройка в почте", "почтовый агент"),
           "calls": ("Облачная телефония", "Звонят всем, соединён один"), "win": ("соединён", "ответил первым")},
}


def band_agents(s, t, x, y, end):
    """Four words, one definition, three channels between x and end; y is the middle."""
    mid = x + (end - x) * (.47 if s.w == 1200 else .44)
    out = mid + 34
    size = 26 if s.w == 1200 else 24
    for i, (word, c) in enumerate(zip(t["words"], FOUR)):
        yy, yb = y - 45 + i * 30, y - 25.5 + i * 17
        x1 = s.text(x, yy + 8, word, size, c, 600, extra=s.fade(.1 + i * .15)) + 10
        s.path(f"M{num(x1)} {yy}C{num(x1 + (mid - x1) * .6)} {yy} {num(x1 + (mid - x1) * .4)} {yb} {num(mid)} {yb}", c, 5, None, s.grow(.4 + i * .15, 1.3 + i * .15))
        s.rect(mid, y - 34 + i * 17, 34, 17, c, 0, extra=s.fade(1.2 + i * .15, .2))
    reach = 100 if s.w == 1200 else 44
    for k, name in enumerate(t["to"]):
        for i, c in enumerate(FOUR):
            a, b = y - 25.5 + i * 17, y - 46 + k * 46 + (i - 1.5) * 5
            s.path(f"M{num(out)} {a}C{num(out + reach * .6)} {a} {num(out + reach * .4)} {b} {num(out + reach)} {b}", c, 3.4, None, s.grow(2, 2.8))
        s.text(out + reach + 14, y - 38 + k * 46, name, size, "ink", 400, extra=s.fade(2.6), fit=end - out - reach - 14)


def band_calls(s, t, x, y, end):
    wide = s.w == 1200
    a, g = (x + 215, x + 422) if wide else (x + 96, x + 272)
    s.path(wave(x + 6, a, y, 28, 9, 1.3), "amb", 4, None, ROUND + " " + s.anim([(0, "opacity:.3"), (.4, "opacity:.3"), (1.2, "opacity:1")]))
    for i in range(4):
        yy, win = y - 45 + i * 30, i == 1
        d = f"M{num(a + 10)} {y}C{num(a + 40)} {y} {num(a + 30)} {yy} {num(a + 70)} {yy}H{num(g)}"
        s.path(d, "line", 3, None, 'stroke-dasharray="3 9" ' + ROUND)
        for j in range(4):
            s.path(f"M{num(g - 100 + j * 24)} {yy - 8}v16", "muted", 4, None, ROUND + " " + s.anim(
                [(0, "opacity:.2"), (1.2 + j * .1, "opacity:.2"), (1.4 + j * .1, "opacity:1"), (1.7 + j * .1, "opacity:.3"), (2 + j * .1, "opacity:1")]))
        if win:
            s.path(d, "amb", 5, None, s.grow(2.6, 3.3))
    s.path(f"M{num(g)} {y - 58}v116", "ink", 5, None, ROUND)
    s.path(f"M{num(g)} {y - 15}h44", "amb", 9, None, s.grow(3.3, 3.6))
    s.circle(g + 56, y - 15, 12, "amb", extra=s.fade(3.5))
    s.text(g + 80, y - 7, t["win"][0], 26 if wide else 24, "ink", 600, extra=s.fade(3.6), fit=end - g - 80)
    s.text(g + 80, y + 25, t["win"][1], 24, "muted", extra=s.fade(3.7), fit=end - g - 80)


def pills(s, x, y, labels):
    for i, p in enumerate(labels):
        w = s.width(p, 24, 600) + 36
        s.rect(x, y, w, 42, "panel", 21, "cya" if i == 0 else "line", 2)
        s.text(x + 18, y + 29, p, 24, "ink", 600)
        x += w + 12


def banner(lang, theme, mobile):
    t = BANNER[lang]
    count = len(yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))["cases"])
    labels = [p.format(n=count) for p in t["pills"]]
    if mobile:
        s = Drawing(600, 916, theme, 5)
        for i, line in enumerate(t["name"]):
            s.text(32, 56 + i * 32, line, 24, "brand", 700, track=1, fit=440)
        s.text(568, 56, t["mark"], 26, "cya", 700, "end")
        for i, line in enumerate(t["title"]):
            s.text(32, 164 + i * 64, line, 66, "ink", 700)
        pills(s, 32, 262, labels)
        for y, k, draw in ((348, "agents", band_agents), (640, "calls", band_calls)):
            s.path(f"M32 {y}H568", "edge", 2)
            s.text(32, y + 52, t[k][0], 36, "ink", 700)
            s.text(32, y + 88, t[k][1], 26, "muted", fit=536)
            draw(s, t, 32, y + 178, 572)
        return s
    s = Drawing(1200, 500, theme, 5)
    s.text(48, 60, " ".join(t["name"]).replace("- ", "-"), 24, "brand", 700, track=1.5)
    s.text(1152, 60, t["mark"], 26, "cya", 700, "end")
    end = s.text(48, 130, " ".join(t["title"]), 64, "ink", 700)
    pills(s, end + 40, 90, labels)
    for y, k, draw in ((256, "agents", band_agents), (420, "calls", band_calls)):
        s.path(f"M48 {y - 86}H1152", "edge", 2)
        s.text(48, y - 4, t[k][0], 34, "ink", 700)
        s.text(48, y + 30, t[k][1], 24, "muted", fit=390)
        draw(s, t, 470, y, 1160)
    return s


# --- agents: hero ----------------------------------------------------------------------------------------------------
BUILDER = {
    "en": {"head": ("Describe the task", "in prose, get", "a working agent"), "window": "Agent builder", "brief": "Brief", "def": "Agent definition",
           "chat": "Website chat", "addin": "Mail add-in", "mail": "Email agent", "steps": ("Email received", "Type determined", "Case opened"),
           "lines": ("Answer site visitors.", "Sort incoming email.", "Use the tools.", "Rely on the documents.")},
    "ru": {"head": ("Опиши задачу", "прозой, получи", "рабочего агента"), "window": "Конструктор агента", "brief": "Описание", "def": "Определение агента",
           "chat": "Чат на сайте", "addin": "Надстройка в почте", "mail": "Почтовый агент", "steps": ("Письмо получено", "Тип определён", "Кейс заведён"),
           "lines": ("Отвечай посетителям", "сайта. Сортируй", "входящую почту.", "Пользуйся", "инструментами.", "Опирайся на", "документы.")},
}


def brief_box(s, t, x, y, w, h, size):
    s.rect(x, y, w, h, "hi", 12)
    for i, line in enumerate(t["lines"]):
        end = s.text(x + 18, y + 38 + i * 33, line, size, "ink", extra=s.fade(.1 + i * .2, .2), fit=w - 36)
    s.path(f"M{num(end + 7)} {y + 38 + i * 33 - 21}v27", "cya", 3, None, s.fade(.1 + i * .2, .1))


def parts_box(s, lang, x, y, w):
    for i, (name, c) in enumerate(zip(PARTS[lang], FOUR)):
        yy = y + i * 66
        s.rect(x, yy, w, 58, "hi", 12)
        s.open(s.fade(1.6 + i * .25))
        s.rect(x, yy, 10, 58, c, 5)
        s.text(x + 28, yy + 38, name[0].upper() + name[1:], 28, "ink", 600)
        tick(s, x + w - 30, yy + 29, 14, c)
        s.close()


def chat_card(s, t, x, y, w, start):
    s.open(s.fade(start, .5, 30))
    s.rect(x, y, w, 180, "panel", 16, "edge")
    s.circle(x + 28, y + 32, 8, "grn")
    s.text(x + 48, y + 41, t["chat"], 26, "ink", 600)
    s.rect(x + w - 190, y + 62, 172, 38, "cya", 14)
    bars(s, x + w - 172, y + 77, (134,), "on")
    s.rect(x + 18, y + 110, 210, 54, "hi", 14)
    bars(s, x + 36, y + 124, (166, 110), "muted", 8, 18)
    s.close()


def addin_card(s, t, x, y, w, start):
    s.open(s.fade(start, .5, 30))
    s.rect(x, y, w, 176, "panel", 16, "edge")
    s.text(x + 20, y + 40, t["addin"], 26, "ink", 600)
    half = (w - 52) / 2
    s.rect(x + 20, y + 58, half, 98, "hi", 10)
    bars(s, x + 36, y + 76, (half - 40, half - 70, half - 52))
    s.rect(x + 32 + half, y + 58, half, 98, "hi", 10, "cya", 3)
    bars(s, x + 48 + half, y + 76, (half - 40, half - 64), "ink")
    s.rect(x + 48 + half, y + 112, 64, 18, "cya", 9)
    s.close()


def mail_card(s, t, x, y, w, start):
    s.open(s.fade(start, .5, 30))
    s.rect(x, y, w, 176, "panel", 16, "edge")
    s.text(x + 20, y + 40, t["mail"], 26, "ink", 600)
    s.path(f"M{x + 32} {y + 72}v72", "line", 3)
    for i, step in enumerate(t["steps"]):
        tick(s, x + 32, y + 72 + i * 36, 11, "grn", s.fade(start + .5 + i * .2, .2))
        s.text(x + 56, y + 81 + i * 36, step, 24, "muted")
    s.close()


def agent_hero(lang, theme, mobile):
    t = BUILDER[lang]
    if mobile:
        s = Drawing(600, 1014 + 33 * len(t["lines"]) + 30, theme, 5)
        for i, line in enumerate(t["head"]):
            s.text(32, 74 + i * 56, line, 50, "ink", 700)
        box = 30 + 33 * len(t["lines"])
        y = 274 + box + 14
        s.rect(24, 220, 552, y + 90, "panel", 18, "edge")
        s.text(48, 260, t["brief"], 24, "muted")
        brief_box(s, t, 44, 274, 512, box, 28)
        s.text(48, y + 18, t["def"], 24, "muted")
        parts_box(s, lang, 44, y + 30, 512)
        chat_card(s, t, 24, y + 330, 552, 2.9)
        for x, draw, start in ((24, addin_card, 3.15), (306, mail_card, 3.4)):
            draw(s, t, x, y + 526, 270, start)
        return s
    s = Drawing(1200, 640, theme, 5)
    for i, line in enumerate(t["head"]):
        s.text(48, 86 + i * 54, line, 50, "ink", 700)
    s.rect(48, 226, 736, 388, "panel", 18, "edge")
    s.text(72, 268, t["window"], 26, "ink", 600)
    s.path("M49 288H783", "edge", 2)
    s.text(72, 320, t["brief"], 24, "muted")
    brief_box(s, t, 72, 332, 316, 258, 27)
    s.text(416, 320, t["def"], 24, "muted")
    parts_box(s, lang, 416, 332, 344)
    chat_card(s, t, 824, 40, 328, 2.9)
    addin_card(s, t, 824, 239, 328, 3.15)
    mail_card(s, t, 824, 438, 328, 3.4)
    return s


# --- agents: diagram -------------------------------------------------------------------------------------------------
FLOW = {"en": {"brief": "Brief in words", "meta": "meta-agent", "subs": "sub-makers", "def": "One definition", "def1": "Definition", "to": "Three channels", "to1": "Channels", "tenant": "one tenant"},
        "ru": {"brief": "Описание словами", "meta": "мета-агент", "subs": "суб-мейкеры", "def": "Одно определение", "def1": "Определение", "to": "Три канала", "to1": "Каналы", "tenant": "один арендатор"}}


def agent_flow(lang, theme, mobile):
    t = FLOW[lang]
    if mobile:
        s = Drawing(600, 1276, theme, 12, CYCLES)
        s.rect(20, 40, 560, 1212, None, 18, "line", 2.5, 'stroke-dasharray="10 8"')
        w = s.width(t["tenant"], 24, 600) + 28
        s.rect(300 - w / 2, 24, w, 32, "bg")
        s.text(300, 48, t["tenant"], 24, "muted", 600, "middle")
        s.text(48, 104, t["brief"], 26, "muted")
        for i, (a, b) in enumerate(BRIEF[lang]):
            s.text(48, 148 + i * 42, f"{a} {b}", 32, "ink", 600)
        for i in range(4):
            o = (i - 1.5) * 14
            s.path(f"M{300 + o * 5} 292C{300 + o * 5} 320 {300 + o} 316 {300 + o} 350", "ink", 4, None, s.grow(.6 + i * .1, 1.6 + i * .1))
        s.rect(196, 350, 208, 60, "ink", 14)
        s.text(300, 390, t["meta"], 30, "bg", 700, "middle", fit=190)
        top = 576
        s.text(166, 517, t["subs"], 26, "muted")
        s.text(214, 562, t["def"], 26, "ink", 600)
        for i, c in enumerate(FOUR):
            x, y = 222 + i * 18, top + i * 62 + 31
            lane = 142 - i * 26
            d = f"M{x} 410C{x} 450 {lane} 430 {lane} 500V{y - 26}Q{lane} {y} {lane + 26} {y}H214"
            s.path(d, c, 6, None, s.grow(2.2 + i * .25, 4 + i * .25))
            s.circle(lane, 508, 9, "bg", c, 5, s.fade(3 + i * .25))
            s.open(s.fade(4 + i * .25))
            s.rect(214, y - 31, 340, 62, c)
            s.text(384, y + 10, PARTS[lang][i], 30, "on", 700, "middle")
            s.close()
            for k, xx in enumerate((112, 300, 488)):
                a, b = 330 + i * 36, xx + (i - 1.5) * 13
                s.path(f"M{a} 824C{a} 896 {b} 886 {b} 972", c, 5, None, s.grow(5.6, 7.2))
                s.rect(b - 6.5, 972, 13, 16, c, 0, extra=s.fade(7.1, .2))
        s.text(300, 1196, t["to"], 26, "muted", 400, "middle")
        for k, xx in enumerate((112, 300, 488)):
            s.open(s.fade(7.2))
            s.text(xx, 1036, CHANNELS[lang][k][0], 30, "ink", 700, "middle", fit=172)
            s.text(xx, 1072, CHANNELS[lang][k][1], 26, "muted", 400, "middle", fit=172)
            s.close()
        s.path("M112 1126V1142H488V1126M300 1142V1158", "line", 2.5)
        return s
    s = Drawing(1200, 680, theme, 12, CYCLES)
    s.rect(24, 44, 1152, 612, None, 18, "line", 2.5, 'stroke-dasharray="10 8"')
    w = s.width(t["tenant"], 24, 600) + 28
    s.rect(600 - w / 2, 28, w, 32, "bg")
    s.text(600, 52, t["tenant"], 24, "muted", 600, "middle")
    cy, bh, x0, x1 = 378, 76, 728, 914
    s.text(56, 114, t["brief"], 26, "muted")
    s.text((x0 + x1) / 2, 114, t["def1"], 26, "muted", 400, "middle")
    s.text(1012, 114, t["to1"], 26, "muted")
    s.text(636, 114, t["subs"], 26, "muted", 400, "middle")
    for i, (a, b) in enumerate(BRIEF[lang]):
        y, c, yb = 196 + i * 120, FOUR[i], cy + (i - 1.5) * bh
        s.text(56, y, a, 36, "ink", 700)
        s.text(56, y + 36, b, 28, "ink")
        for j in range(5):
            o = (j - 2) * 11
            m = cy + (i - 1.5) * 15 + (j - 2) * 2.4
            s.path(f"M320 {num(y + 4 + o)}C380 {num(y + 4 + o)} 370 {num(m)} 424 {num(m)}", "ink", 1.8, None, s.grow(.4 + i * .25, 1.7 + i * .25))
            m = cy + (i - 1.5) * 24 + (j - 2) * 4
            s.path(f"M566 {num(m)}C640 {num(m)} 640 {num(yb + o)} {x0} {num(yb + o)}", c, 2.4, None, s.grow(2.6 + i * .3, 4 + i * .3))
        s.circle(636, (cy + (i - 1.5) * 24 + yb) / 2, 17, "bg", c, 5, s.fade(3.1 + i * .3))
        s.open(s.fade(3.9 + i * .3))
        s.rect(x0, yb - bh / 2, x1 - x0, bh, c)
        s.text((x0 + x1) / 2, yb + 10, PARTS[lang][i], 30, "on", 700, "middle", fit=164)
        s.close()
    s.rect(424, cy - 56, 142, 112, "ink", 16)
    s.text(495, cy + 9, t["meta"], 27, "bg", 700, "middle", fit=128)
    for k, (a, b) in enumerate(CHANNELS[lang]):
        yy = cy - 152 + k * 152
        for i, c in enumerate(FOUR):
            ys, ye = cy + (i - 1.5) * bh, yy + (i - 1.5) * 12
            s.path(f"M{x1} {ys}C{x1 + 46} {ys} {x1 + 24} {ye} 988 {ye}", c, 5, None, s.grow(5.6, 7))
            s.rect(988, ye - 6, 12, 12, c, 0, extra=s.fade(6.9, .2))
        s.open(s.fade(7))
        s.text(1012, yy - 3, a, 28, "ink", 700, fit=148)
        s.text(1012, yy + 28, b, 25, "muted", fit=148)
        s.close()
    return s


# --- telephony: hero -------------------------------------------------------------------------------------------------
SCREENS = {
    "en": {"head": ("One problem,", "seen three times"), "a": ("Who is on the line", "External phone system"), "b": ("Who answered first", "Ring-all routing"),
           "c": ("What the caller said", "Voice AI"), "op": "Operator", "state": ("available", "on a call", "available", "logged out"), "was": "available", "mirror": "Mirror reconciled",
           "won": "7: connected", "result": "Structured result"},
    "ru": {"head": ("Одна задача,", "увиденная трижды"), "a": ("Кто на линии", "Внешняя телефония"), "b": ("Кто ответил первым", "Ring-all маршрутизация"),
           "c": ("Что сказал звонящий", "Голосовой ИИ"), "op": "Оператор", "state": ("свободен", "на линии", "свободен", "вышел"), "was": "свободен", "mirror": "Зеркало сверено",
           "won": "7: соединён", "result": "Структурированный итог"},
}


def frame(s, x, y, w, h, title):
    s.rect(x, y, w, h, "panel", 18, "edge")
    s.text(x + 22, y + 44, title, 28, "ink", 700, fit=w - 44)
    s.path(f"M{x + 1} {y + 64}H{x + w - 1}", "edge", 2)


def on_line(s, t, x, y, w):
    for i, state in enumerate(t["state"]):
        yy, live = y + 100 + i * 58, i == 1
        person(s, x + 42, yy)
        s.text(x + 76, yy + 9, f"{t['op']} {i + 1}", 25, "ink", 600)
        right = x + w - 24
        extra = s.fade(.9, .2) if live else ""
        if live:  # the state before the event arrives
            old = s.anim([(0, "opacity:1"), (.7, "opacity:1"), (.8, "opacity:0")])
            s.text(right, yy + 8, t["was"], 24, "muted", anchor="end", extra='opacity="0" ' + old)
        s.text(right, yy + 8, state, 24, "amb" if live else "muted", 700 if live else 400, "end", extra)
    s.rect(x + 16, y + 314, w - 32, 50, "hi", 12, "grn", 2.5, s.fade(1.3))
    tick(s, x + 44, y + 339, 13, "grn", s.fade(1.4))
    s.text(x + 70, y + 348, t["mirror"], 25, "ink", 600, extra=s.fade(1.4), fit=w - 100)


def ring_all(s, t, x, y, w):
    for i in range(4):
        yy, win = y + 106 + i * 72, i == 2
        s.rect(x + 14, yy - 32, w - 28, 64, "hi", 14)
        if win:
            s.rect(x + 14, yy - 32, w - 28, 64, "amb", 14, extra=s.fade(2.9))
        person(s, x + 46, yy, "panel")
        name, right = f"{t['op']} {i + 5}", x + w - 48  # other operators than on the first screen
        if win:
            gone = 'opacity="0" ' + s.anim([(0, "opacity:1"), (2.9, "opacity:1"), (3, "opacity:0")])
            s.text(x + 80, yy + 9, name, 25, "ink", 600, extra=gone)
            s.open(gone)
            receiver(s, right, yy + 4, "muted", s.shake(1.3 + i * .05, 2.95))
            s.close()
            s.open(s.fade(2.9))
            s.text(x + 80, yy + 9, t["won"], 26, "on", 700)
            s.circle(right, yy, 15, "on")
            s.path(f"M{num(right - 7)} {yy + 1}l5 5l9 -11", "amb", 3.6, None, ROUND + ' stroke-linejoin="round"')
            s.close()
        else:
            s.text(x + 80, yy + 9, name, 25, "ink", 600)
            receiver(s, right, yy + 4, "muted", s.shake(1.3 + i * .05, 2.95))


def heard(s, t, x, y, w):
    for i, (caller, share) in enumerate(((1, .62), (0, .7), (1, .5))):
        bw = round((w - 36) * share)
        bx, by = x + 18 if caller else x + w - 18 - bw, y + 82 + i * 58
        s.open(s.fade(1.6 + i * .4))
        s.rect(bx, by, bw, 48, "hi" if caller else "cya", 16)
        s.path(wave(bx + 20, bx + bw - 18, by + 24, 13, 10, 1.3 + i * .3), "amb" if caller else "on", 4, None, ROUND)
        s.close()
    s.open(s.fade(3.3, .5, 20))
    s.rect(x + 16, y + 260, w - 32, 104, "panel", 14, "cya", 2.5)
    s.text(x + 34, y + 292, t["result"], 24, "ink", 700, fit=w - 68)
    for i, bw in enumerate((150, 110)):
        tick(s, x + 46, y + 316 + i * 28, 10, "grn")
        bars(s, x + 66, y + 312 + i * 28, (bw,))
    s.close()


def phone_hero(lang, theme, mobile):
    t = SCREENS[lang]
    spots = ((24, 176), (24, 640), (24, 1104)) if mobile else ((48, 162), (424, 162), (800, 162))
    s = Drawing(600, 1560, theme, 5) if mobile else Drawing(1200, 640, theme, 5)
    if mobile:
        for i, line in enumerate(t["head"]):
            s.text(32, 74 + i * 56, line, 50, "ink", 700)
    else:
        s.text(48, 96, " ".join(t["head"]), 54, "ink", 700)
    for k, draw, (x, y) in zip("abc", (on_line, ring_all, heard), spots):
        w, h = 552 if mobile else 352, 380
        frame(s, x, y, w, h, t[k][0])
        draw(s, t, x, y, w)
        s.text(x + w / 2, y + h + 40, t[k][1], 26, "muted", 600, "middle")
    return s


# --- telephony: diagram ----------------------------------------------------------------------------------------------
CALL = {"en": {"title": "One call in time", "call": "Caller", "menu": "Menu", "ai": "Voice AI", "be": "Backend", "all": ("Everyone", "available"), "says": "reports", "does": "decides",
               "lock": "one lock", "won": "first: connected", "late": "hung up", "ms": "milliseconds", "later": ("milliseconds", "later")},
        "ru": {"title": "Один звонок во времени", "call": "Звонящий", "menu": "Меню", "ai": "Голосовой ИИ", "be": "Backend", "all": ("Все", "свободные"), "says": "сообщает", "does": "решает",
               "lock": "одна блокировка", "won": "первый: соединён", "late": "завершён", "ms": "миллисекунды", "later": ("на миллисекунды", "позже")}}


def playhead(s, stops, start, size, axis):
    """The part of the call that is still to come is covered, not dimmed: dimmed text would be too faint to read. In the still frame the marker is parked out of sight."""
    park = start + size + 60
    at = (lambda v: f"transform:translate({v - park}px,0px)") if axis == "x" else (lambda v: f"transform:translate(0px,{v - park}px)")
    s.open('clip-path="url(#all)"')
    s.open(s.anim([(0, at(start))] + [(sec, at(v)) for sec, v in stops] + [(s.seconds, at(park))]))
    if axis == "x":
        s.rect(park, 92, 1000, 664, "bg")
        s.path(f"M{park} 100V752", "ink", 3)
        s.path(f"M{park - 10} 92h20l-10 14z", None, 0, "ink")
    else:
        s.rect(4, park, 592, 1300, "bg")
        s.path(f"M14 {park}H586", "ink", 3)
        s.path(f"M14 {park - 10}v20l14 -10z", None, 0, "ink")
    s.close()
    s.close()


def phone_flow(lang, theme, mobile):
    t = CALL[lang]
    if mobile:
        s = Drawing(600, 1190, theme, 18, CYCLES, flat=True)
        s.text(32, 66, t["title"], 40, "ink", 700)
        s.text(32, 124, t["call"], 26, "ink", 600)
        s.path(wave(146, 1150, 74, 24, 9, 1.1, ((640, 940),), True), "amb", 4, None, ROUND)
        s.rect(200, 170, 200, 60, "panel", 8, "ink", 2.5)
        for i in range(3):
            s.circle(250 + i * 50, 200, 12 if i == 1 else 6, "amb" if i == 1 else "muted")
        s.text(420, 210, t["menu"], 28, "ink", 600)
        s.rect(200, 290, 64, 230, "hi", 8, "cya")
        s.path(wave(304, 510, 232, 20, 9, 1.7, (), True), "cya", 4, None, ROUND)
        s.text(290, 414, t["ai"], 28, "ink", 600)
        for i, y in enumerate((340, 450)):
            s.path(f"M108 {y}H190m-10 -7l10 7l-10 7", "amb", 2.5)
            s.path(f"M192 {y + 32}H112m10 -7l-10 7l10 7", "cya", 2.5)
        s.path("M232 520V584m-8 -10l8 10l8 -10", "cya", 3)
        s.text(252, 562, t["says"], 26, "cya", 600)
        s.rect(200, 590, 200, 56, "ink", 8)
        s.text(300, 628, t["does"], 30, "bg", 700, "middle")
        s.text(420, 628, t["be"], 28, "ink", 600)
        xs, y0, gate = (200, 300, 400, 500), 700, 900
        s.path(f"M300 646V{y0}M200 {y0}H500", "ink", 2.5)
        s.text(568, 686, " ".join(t["all"]), 24, "ink", 600, "end", fit=250)
        for i, x in enumerate(xs):
            s.circle(x, y0, 5, "ink")
            s.path(f"M{x} {y0}V{gate + 34 if i == 3 else gate}", "line", 1.5)
            y = y0 + 24
            while y < (gate + 34 if i == 3 else gate - 8):
                s.path(f"M{x - 15} {y}h30", "muted", 5, None, ROUND)
                y += 16
        s.path(f"M150 {gate}H540", "ink", 4)
        lock(s, 150, gate + 2)
        s.rect(278, gate, 44, 220, "amb")
        s.text(208, gate + 258, t["won"], 26, "ink", 700)
        s.path("M489 948l22 22m0 -22l-22 22", "muted", 5, None, ROUND)
        s.text(568, 1010, t["late"], 25, "muted", 600, "end")
        for i, line in enumerate(t["later"]):
            s.text(568, 1042 + i * 30, line, 24, "muted", 400, "end")
        s.text(120, 950, t["lock"].split(" ")[0], 24, "ink", 600)
        s.text(120, 980, t["lock"].split(" ", 1)[1], 24, "ink", 600, fit=152)
        playhead(s, ((1.2, 170), (2.4, 280), (5.2, 520), (6.4, 650), (8.2, 880), (9.4, 908), (10.6, 960), (11.6, 1160), (12, 1250)), 140, 1050, "y")
        return s
    s = Drawing(1200, 760, theme, 18, CYCLES, flat=True)
    left, right = 236, 1152
    y = dict(call=150, menu=232, ai=314, be=396, p1=498, p2=560, p3=622, p4=684)
    menu, ai, ai2, be2, gate, late = 310, 420, 620, 712, 914, 946
    for k, yy in y.items():
        end = {"be": gate, "p1": gate, "p3": gate, "p4": late}.get(k, right)
        s.path(f"M{left} {yy}H{end}", "line", 1.5)
        if k in t:
            s.text(48, yy + 9, t[k], 28, "ink", 600)
    for i, line in enumerate(t["all"]):
        s.text(48, 584 + i * 31, line, 28, "ink", 600)
    s.path("M204 484H192V698H204", "muted", 2.5)
    s.text(48, 68, t["title"], 40, "ink", 700)
    s.path(wave(left, right, y["call"], 26, 8, 1.1, ((ai2 + 8, gate),)), "amb", 4, None, ROUND)
    s.rect(menu, y["menu"] - 24, 100, 48, "panel", 8, "ink", 2.5)
    for i in range(3):
        s.circle(menu + 23 + i * 27, y["menu"], 11 if i == 1 else 5, "amb" if i == 1 else "muted")
    s.rect(ai, y["ai"] - 30, ai2 - ai, 60, "hi", 8, "cya")
    s.path(wave(ai + 14, ai2 - 10, y["ai"], 20, 8, 1.7), "cya", 4, None, ROUND)
    for x in (ai + 46, ai + 126):
        s.path(f"M{x} {y['call'] + 32}V{y['ai'] - 38}m-7 -10l7 10l7 -10", "amb", 2.5)
        s.path(f"M{x + 32} {y['ai'] - 36}V{y['call'] + 38}m-7 10l7 -10l7 10", "cya", 2.5)
    s.path(f"M{ai2} {y['ai']}h28V{y['be'] - 32}m-8 -10l8 10l8 -10", "cya", 3)
    s.text(ai2 + 42, y["ai"] + 34, t["says"], 26, "cya", 600)
    s.rect(ai2 + 4, y["be"] - 26, 118, 52, "ink", 8)
    s.text(ai2 + 63, y["be"] + 9, t["does"], 28, "bg", 700, "middle", fit=104)
    s.path(f"M{be2 + 12} {y['be'] + 26}V{y['p4']}", "ink", 2.5)
    for i, k in enumerate(("p1", "p2", "p3", "p4")):
        s.circle(be2 + 12, y[k], 5, "ink")
        x = be2 + 32
        while x < (late if i == 3 else gate) - 6:
            s.path(f"M{x} {y[k] - 13}v26", "muted", 5, None, ROUND)
            x += 15
    s.path(f"M{gate} {y['be']}V{y['p4'] + 26}", "ink", 4)
    lock(s, gate, y["be"])
    s.text(gate + 34, y["be"] + 9, t["lock"], 26, "ink", 600)
    s.rect(gate, y["p2"] - 20, right - gate, 40, "amb")
    s.text((gate + right) / 2, y["p2"] + 9, t["won"], 26, "on", 700, "middle", fit=220)
    s.path(f"M{late + 6} {y['p4'] - 11}l22 22m0 -22l-22 22", "muted", 5, None, ROUND)
    s.text(late + 42, y["p4"] + 9, t["late"], 26, "muted", 600)
    s.path(f"M{gate} {y['p4'] + 40}v10H{late + 6}v-10", "muted", 2.5)
    s.text(late + 18, y["p4"] + 57, t["ms"], 24, "muted")
    playhead(s, ((1.2, menu), (2.6, ai), (5.4, ai2), (6.6, be2 + 12), (8.2, gate - 24), (9.4, gate + 6), (10.4, late + 14), (11.6, right + 8), (12, left + 916 + 60)), left, 916, "x")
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
