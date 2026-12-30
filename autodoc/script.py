"""Script writing and fact-checking, grounded in the research text."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from . import actors as A, anim, cartoon as C, sets as SETS, stats
from .llm import LLM
from .research import Research
from .util import log


@dataclass
class Scene:
    narration: str
    visual_query: str
    fallback_query: str = ""
    visual: dict | None = None      # 2D animation spec (see anim.py); None = use an image
    chapter: str = ""               # long videos: a YouTube chapter starts at this scene
    image: str = ""                 # "real" look: what the AI image shows (photoreal 3D render)
    label: str = ""                 # "real" look: a small on-screen callout ("dark spots")
    motion: str = ""                # "real" look: what moves in the AI video clip
    sound: str = ""                 # a laugh, chuckle, sigh or gasp the voice makes with this line (never in the captions)


@dataclass
class Script:
    kind: str                      # "long" | "short"
    title: str
    description: str
    tags: list[str]
    thumbnail_text: str
    scenes: list[Scene]
    factcheck: dict = field(default_factory=dict)
    captions: dict = field(default_factory=dict)   # platform -> post text (instagram, tiktok)

    @property
    def words(self) -> int:
        return sum(len(s.narration.split()) for s in self.scenes)

    def to_dict(self) -> dict:
        return asdict(self)


def from_dict(d: dict) -> Script:
    scenes = [Scene(**{k: v for k, v in sc.items() if k in ("narration", "visual_query", "fallback_query", "chapter", "image", "label", "motion", "sound")},
                    visual=anim.validate(sc.get("visual")))
              for sc in d["scenes"]]
    return Script(kind=d["kind"], title=d["title"], description=d.get("description", ""), tags=d.get("tags", []),
                  thumbnail_text=d.get("thumbnail_text", ""), scenes=scenes, factcheck=d.get("factcheck", {}),
                  captions=d.get("captions", {}))


def joke_words(cfg: dict, kind: str) -> int:
    """The most words a script may have once its jokes are in; 0 = this format gets no jokes. The lively voice talks fast:
    146 words came out at 44 seconds."""
    return int(word_budget(cfg, kind) * 1.3) if cfg["formats"][kind].get("jokes") else 0


def word_budget(cfg: dict, kind: str) -> int:
    return int(cfg["formats"][kind]["target_seconds"] / 60 * cfg["tts"]["words_per_minute"])


SYSTEM = """You are the head writer of the YouTube channel "{name}" ({niche}).
Narrator style: {style}
HARD RULES:
- Use ONLY facts stated in the SOURCE. Never invent names, dates, numbers, quotes, studies or causes.
- If the source hedges ("may", "estimated", "thought to"), the script hedges too.
- Write for the ear: short sentences, concrete images, no lists, no headings, no emojis.
- Use words a 12-year-old knows: "blood vessels in your skin tighten", not "peripheral vasoconstriction". If a
  medical term is the point of the video, say it once and explain it in the same sentence. Skip source details
  that only a specialist would follow.
{extra_rules}- Respond with a single JSON object and nothing else."""

DEFAULT_LONG_STRUCTURE = """1. Cold open (2-3 sentences): the most striking moment or question. No greeting, no channel intro.
2. Context: where, when, who.
3. The story told in chronological order, building tension.
4. What we know now / the explanation, including honest uncertainty.
5. A reflective close, then exactly once: "{cta}".
"""

DEFAULT_SHORT_STRUCTURE = """- Sentence 1 is the question the video answers, under 14 words, ending in "?".
- Then 3-5 fast sentences that build towards the answer with concrete detail.
- The last sentence answers the question in plain words."""

DEFAULT_VISUAL_HINT = 'a REAL photo, painting, map or document (e.g. "Leonid Kulik 1927", "Siberian taiga forest")'

ANIMATION_GUIDE = """{mode_line}
The video is a stick-figure cartoon STORY: a main character ("you") lives through the topic in everyday places
(eats a donut in the kitchen, scrolls the phone in bed at 2 AM, the doctor explains at the clinic), and we cut
"inside the body" to show what happens (molecules docking, sugar travelling to the brain, a beating heart).
Use "story" for about 65% of scenes, the other types for the inside-the-body moments. Keep the same main character.
Every word or number shown on screen must come from the SOURCE. Keep on-screen text short.
Animation types ("visual" objects):
- {{"type":"story","setting":"{settings}","characters":[{{"who":"{outfits}","action":"{story_actions}","expression":"optional: {expressions}","item":"optional prop in hand: {props}","talking":false}}, ... 1-3 characters],"thought":"optional prop/actor shown in a thought bubble","sign":"optional short on-screen tag, e.g. 2:00 AM or 30 minutes later"}}
    ("sleep"/"lie" put the character in bed: setting must be bedroom or bedroom_night; "walk" walks in from the side;
     put the main character first; use doctor/scientist characters to explain, "talking": true makes the mouth move)
- {{"type":"scene","title":"optional, max 6 words","actors":[{{"actor":"name","action":"optional","label":"1-2 words"}}, ... 1-3 actors],"motion":"arrow|travel|none","caption":"optional, max 6 words"}}
    actors: {actors}
    actions: person = {person_actions}; brain = pulse|spark|sleepy; cell = idle|happy|sad|eat
    (actors appear left to right; "arrow"/"travel" animates something moving from one to the next)
- {{"type":"person","title":"optional","action":"{person_actions}","item":"optional actor held in hand, e.g. coffee|apple|water|phone|pill|alcohol","thought":"optional actor in a thought bubble","label":"max 8 words"}}
- {{"type":"dock","title":"...","key":"molecule that fits, e.g. Adenosine","receptor":"e.g. Adenosine receptor","blocker":"optional molecule that blocks it, e.g. Caffeine","label":"optional"}}   (lock-and-key: hormones, neurotransmitters, drugs)
- {{"type":"body","organ":"brain|eyes|mouth|lungs|heart|liver|stomach|pancreas|kidneys|intestines|bladder|muscles|fat|skin|blood","label":"what it does, max 8 words"}}
- {{"type":"particles","label":"...","from":"e.g. Bloodstream","to":"e.g. Muscle cell","particle":"e.g. Glucose","mode":"enter|flow"}}
- {{"type":"flow","title":"...","nodes":["2-5 short steps, 1-2 words each"]}}
- {{"type":"timeline","title":"...","steps":[{{"time":"e.g. 20 min","label":"max 5 words"}}, ... 2-5 steps]}}
- {{"type":"chart","title":"...","shape":"rise_then_fall|rise|fall|spike_then_crash|steady|wave","x_label":"time","y_label":"e.g. blood sugar","annotation":"optional, max 6 words"}}   (shape only, no invented data)
- {{"type":"big_number","title":"...","value":"a number from the SOURCE","suffix":"unit","label":"what it means"}}
- {{"type":"compare","title":"...","left":{{"title":"Myth","text":"..."}},"right":{{"title":"Fact","text":"..."}}}}
- {{"type":"list","title":"...","items":["2-4 short takeaways"]}}
Vary the types; never use the same type twice in a row."""

REAL_GUIDE = """
LOOK: photoreal 3D-render explainer (dark, moody studio, cinematic close-ups of hands, food, skin, organs).
For EVERY scene add:
- "image": one vivid image description, 15-35 words: the exact subject and action, close-up, what is in frame
  (e.g. "a hand dropping one clove into an open palm, dark wooden table, warm rim light"). Show the thing the
  sentence talks about. Real people only as hands, arms, skin or silhouettes; no faces, no text or logos.
- "label": 1-3 lowercase words naming the key thing in the image (e.g. "eugenol", "dark spots"), or "".
- "motion": 5-12 words, the ONE gentle movement in that shot for an AI video model (e.g. "honey slowly drips
  from the spoon", "the finger presses the wrist", "steam rises from the cup").
Do NOT add "visual" objects (no cartoon animations). Scenes are short: 4-9 words each, so the cuts are fast."""

LONG_PROMPT = """Write a {words}-word narrated script (about {minutes:.1f} minutes) about: {title}
No greeting, no channel intro, no "in this video".

Structure:
{structure}

Split the narration into {scenes} scenes of 1-3 sentences (25-45 words each).
Give 4-7 scenes a "chapter" (2-5 words) where a new part of the story starts; the FIRST scene must have one.
These become the video's chapters, so make them intriguing (e.g. "The first shiver", "Point of no return").
{animation_guide}
For EVERY scene (also animated ones, as a backup) give "visual_query": 2-5 words to search Wikimedia Commons
for {visual_hint}. Use concrete nouns that an image would be titled with. Also give "fallback_query": a broader query.

JSON shape:
{{"title": "max 70 chars, curiosity-driven but truthful",
  "description": "2-3 sentence YouTube description, no hashtags",
  "tags": ["8-12 search tags"],
  "thumbnail_text": "2-4 punchy words",
  "scenes": [{{"narration": "...", "chapter": "optional", "visual_query": "...", "fallback_query": "...", "visual": {{...optional animation...}}}}]}}

SOURCE ({source_title}):
{source}"""

SHORT_PROMPT = """Write a YouTube Short script ({words} words, about {seconds} seconds) about: {title}

{structure} {teaser}
- {scene_count} scenes, one short sentence each. "visual_query" = 2-5 words to search Wikimedia Commons for {visual_hint}.
{animation_guide}

JSON shape:
{{"title": "max 60 chars, ends with #Shorts",
  "description": "1-2 sentences",
  "tags": ["5-8 tags"],
  "thumbnail_text": "2-3 words",
  "scenes": [{{"narration": "...", "visual_query": "...", "fallback_query": "...", "visual": {{...optional animation...}}}}]}}

SOURCE ({source_title}):
{source}"""

FACTCHECK_PROMPT = """You are a strict fact-checker. Compare every factual claim in the SCRIPT against the SOURCE.
Flag a scene only if it states something the SOURCE does not support (wrong or invented names, dates,
numbers, quotes, causes, or certainty the source does not have). Style choices are fine.
For each flagged scene return a corrected narration of similar length, in the same plain everyday words, that the
SOURCE fully supports. Saying a medical term in simple words is not an error if the meaning is right.

JSON shape: {{"issues": [{{"scene": <index>, "claim": "...", "problem": "...", "fixed_narration": "..."}}]}}
Jokes are not factual claims: leave playful exaggeration, silly comparisons and body parts that "talk" or "complain" alone.
Do flag a joke if a viewer could believe something false because of it, or if it makes a warning sound harmless.
Do NOT flag the show's framing, which is not a factual claim: the narrator introducing himself, the series intro
("Day N of 30:"), the teaser for tomorrow's episode, or a call to follow/subscribe.
Return {{"issues": []}} if everything is supported.

SCRIPT:
{script}

SOURCE:
{source}"""


def _system(cfg: dict) -> str:
    ch = cfg["channel"]
    extra = " ".join((ch.get("extra_rules") or "").split())
    learned = stats.lessons(cfg)
    return SYSTEM.format(name=ch["name"], niche=ch["niche"], style=" ".join(ch["narrator_style"].split()),
                         extra_rules=(f"- {extra}\n" if extra else "") + (f"- {learned}" if learned else ""))


def _anim_guide(cfg: dict) -> str:
    share = int(round(100 * cfg["visuals"].get("animation_share", 1.0)))
    if share <= 0:
        return ""
    if share >= 100:
        mode = 'EVERY scene MUST have a 2D animation in "visual" (no photos are used).'
    else:
        mode = (f"Each scene shows EITHER a real image OR a 2D animation. Use animations for about {share}% of scenes "
                '(put it in "visual"; omit "visual" for image scenes).')
    return ANIMATION_GUIDE.format(mode_line=mode, actors=", ".join(A.ACTOR_NAMES),
                                  person_actions="|".join(A.ACTIONS["person"]), settings="|".join(SETS.SETS),
                                  outfits="|".join(k for k in C.OUTFITS if k != "casual"),
                                  story_actions="|".join(C.ACTIONS), expressions="|".join(C.EXPRESSIONS),
                                  props="|".join(C.PROPS))


HOST_GUIDE = """
THE NARRATOR: {name}. {persona}
- Every word of narration is spoken by {name} in his voice ("I", "you"). Don't spend words introducing him.
- His close-up (talking to camera; his mouth follows the voice). Use it for about 20-40%
  of scenes: the hook, the open loop, the payoff, with a fitting expression each time:
  {{"type":"talk","expression":"smug|happy|shocked|serious|worried","action":"talk|point|shrug|think|wave","item":"optional prop or actor shown next to him","sign":"optional short tag","shot":"close|medium"}}
- Him next to a board (intro/outro): {{"type":"host","text":"max 4 words","subtitle":"optional, max 8 words","action":"wave|talk|point"}}
- Use the other types for what happens in the body or in everyday life; never two "talk" scenes in a row."""

COZY_GUIDE = """
LOOK: relatable "POV" moments in cozy, moody rooms (like the most-viewed animation Shorts), plus big close-ups
that SHOW the body part being described. Mix about 45% "pov", 35% "closeup", 20% "talk"; never repeat a type 3 times in a row.
- {{"type":"pov","setting":"{settings}","pose":"{poses}","expression":"{exprs}","text":"one relatable line shown at the top, lowercase, max 8 words, e.g. pov: it's 3am and you're still scrolling","clock":"optional HH:MM shown on a clock","who":"you|doctor"}}
- {{"type":"closeup","subject":"{subjects}","sign":"short lowercase line at the top, max 6 words","rate":"slow|normal|fast (heart only)"}}
- For "talk" and "closeup", "sign" is that top line: lowercase, conversational, max 6 words.
- Scene 1 should be a pov or closeup that makes people stop scrolling."""

DAYLIGHT_GUIDE = """
LOOK: bright daylight cartoon. Big, colourful, slightly gross close-ups of the exact body part, plus relatable "POV"
moments. The narrator is only a VOICE: never show a doctor, presenter or anyone talking to camera.
Use about 60% "closeup" and 40% "pov"; never the same closeup subject twice in a row.
- {{"type":"closeup","subject":"{subjects}","sign":"short lowercase line at the top, max 6 words","rate":"slow|normal|fast (heart only)"}}
    (blister, bruise, scab, splinter, skin = a slice through the skin; mouth = a sore in the lip; tonsils = white lumps
     in the throat; toenail = a nail edge digging in, or blood under the nail if the sign says "black"; calf = a cramp.
     Only use a subject that matches what the sentence says; otherwise use "pov".)
- {{"type":"pov","setting":"{settings}","pose":"{poses}","expression":"{exprs}","text":"one relatable line shown at the top, lowercase, max 8 words","clock":"optional HH:MM"}}
    (prefer daytime rooms; bedroom_night only if the sentence is about night)
- Scene 1 is a closeup of the thing itself, already happening."""

MODEL_GUIDE = """
LOOK: realistic 3D medical animation: lifelike body parts with real tissue colours, wet surfaces and tiny vessels, in soft
studio light, one camera shot per scene. Never cartoon characters or faces on organs, and never an x-ray or see-through body.
The narrator is only a VOICE: no people, no presenter, no rooms. EVERY scene's "visual" is this one type:
- {{"type":"3d","subject":"{subjects}","action":"{actions}","item":"optional: {items}","sign":"2-5 words shown on a card at the top","rate":"slow|normal|fast"}}
Choose what the sentence is ABOUT, so the picture always shows the thing being said:
- Subjects: skin, blister, bruise, scab, splinter, pimple, goosebumps, wrinkle, bite, sunburn = a block cut through the skin;
  blood = flying through a vessel; nerve = a nerve cell firing; fibres = muscle fibres close up; tonsils = the back of an open mouth;
  toenail = the big toe; vessels = heart and blood vessels; body = a person with the chest and belly opened to show the organs (use it at most twice);
  head, nose, throat = a head cut down the middle, so you see inside.
- Actions: pain = throbbing red; swell / shrink = grows or squeezes; flow = particles move through it (food, drops, air, smoke, take
  the colour of the item); fill = stomach or bladder fills up; glow = switched on; shake = spasm; heal = repair; fight = white cells
  against germs (blood); bleed = blood under a toenail; change = a bruise changing colour; still = just look at it.
- Item = the everyday thing the sentence mentions, floating next to the body; leave it out when nothing fits.
- Never the same subject with the same action twice in a row; cut between the outside, the organ and the cells.
- Signs add a number, a time or the key word from the SOURCE (e.g. "after 24 hours", "3 layers deep"); never a full sentence.
  Scene 1 shows the question and needs no sign. The last scene's sign is the answer in 2-5 words."""

SERIES_GUIDE = """
SERIES: this is day {day} of {total} of "{series}" (a DAY {day}/{total} tag is always on screen; don't say it).
- Scene 1 is the question, no greeting. {scene1}
- {last_line}
- Title: the curiosity question itself, max 55 chars, then " (Day {day}/{total})" (a Short then ends with #Shorts).
  thumbnail_text: 2-4 punchy words of the stakes.
- Sound like a friend telling a wild story, not a textbook: talk to "you", sentences under 14 words,
  plain words (explain any medical term in 3 words or drop it), never copy SOURCE sentences.
- Every middle scene moves the clock forward ("Hour 12:", "Day 3:") or reveals a number; put that in the sign.
- 10-13 scenes; each one must make the viewer need the next."""


def _persona(cfg: dict, research: Research) -> str:
    out = ""
    h = cfg.get("host") or {}
    if h.get("enabled") and h.get("on_screen") is False:
        silent = cfg["visuals"].get("animation_share", 1.0) <= 0
        out += ("\nTHE NARRATOR is a voice, heard but never seen. "
                + " ".join(str(h.get("persona", "")).split()) + ' Speak to "you"; never give the narrator a name or a job.' + (' No "visual" objects.' if silent else ""))
    elif h.get("enabled"):
        out += HOST_GUIDE.format(name=h.get("name", "the host"), persona=" ".join(str(h.get("persona", "")).split()))
    if research.day:
        nxt = ("The LAST scene answers the opening question (no goodbye, no 'follow for more'). "
               + (f"Mention tomorrow's topic ({research.next_title}) only in the description." if research.next_title else ""))
        seen = h.get("enabled") and h.get("on_screen") is not False
        scene1 = ('Scene 1 visual: the narrator close-up reacting, with the stakes as the sign:\n  {"type":"talk",'
                  '"expression":"shocked|serious","action":"talk|shrug","sign":"e.g. 11 DAYS AWAKE","shot":"close"}'
                  if seen else "Scene 1 visual: the body part the question is about, with the stakes as the sign (e.g. 11 DAYS AWAKE).")
        out += SERIES_GUIDE.format(scene1=scene1, day=research.day, total=research.total, series=(cfg.get("series") or {}).get("name", ""),
                                   last_line=nxt)
    return out


def _to_script(kind: str, data: dict) -> Script:
    scenes = [Scene(narration=s["narration"].strip(), visual_query=s.get("visual_query", "").strip(),
                    fallback_query=s.get("fallback_query", "").strip(), visual=anim.validate(s.get("visual")),
                    chapter=str(s.get("chapter") or "").strip()[:40],
                    image=str(s.get("image") or "").strip()[:400], label=str(s.get("label") or "").strip()[:24],
                    motion=str(s.get("motion") or "").strip()[:200])
              for s in data.get("scenes", []) if s.get("narration", "").strip()]
    if not scenes:
        raise ValueError("LLM returned no scenes")
    tags = [t.strip() for t in data.get("tags", []) if t.strip()][:15]
    return Script(kind=kind, title=data.get("title", "").strip()[:100], description=data.get("description", "").strip(),
                  tags=tags, thumbnail_text=data.get("thumbnail_text", "").strip(), scenes=scenes)


def finish_title(title: str, research: Research, kind: str) -> str:
    """Add the series tag and #Shorts where they belong."""
    if research.day and f"day {research.day}/" not in title.lower():
        base = re.sub(r"\s*#shorts\s*", " ", title, flags=re.I).strip()[:60]
        title = f"{base} (Day {research.day}/{research.total})"
    if kind == "short" and "#shorts" not in title.lower():
        title = (title[:90] + " #Shorts").strip()
    return title


def write(llm: LLM, cfg: dict, research: Research, kind: str, teaser: bool = False) -> Script:
    if llm.offline:
        return offline_script(cfg, research, kind)
    words = word_budget(cfg, kind)
    fmt = cfg["formats"][kind]
    if kind == "long":
        ch = cfg["channel"]
        hint = " ".join((ch.get("visual_hint") or DEFAULT_VISUAL_HINT).split())
        prompt = LONG_PROMPT.format(words=words, minutes=fmt["target_seconds"] / 60, title=research.title,
                                    structure=(ch.get("long_structure") or DEFAULT_LONG_STRUCTURE).strip().replace("{cta}", ch["call_to_action"]),
                                    scenes=max(12, words // 38), visual_hint=hint, animation_guide=_anim_guide(cfg),
                                    source_title=", ".join(research.articles) or research.title, source=research.text)
    else:
        ch = cfg["channel"]
        hint = " ".join((ch.get("visual_hint") or DEFAULT_VISUAL_HINT).split())
        prompt = SHORT_PROMPT.format(words=words, seconds=fmt["target_seconds"], title=research.title,
                                     scene_count="4-5" if fmt["target_seconds"] <= 30 else ("10-13" if fmt["target_seconds"] >= 40 else "6-8"),
                                     structure=(ch.get("short_structure") or DEFAULT_SHORT_STRUCTURE).strip(),
                                     teaser='Last line: "Full video on the channel."' if teaser else "",
                                     visual_hint=hint, animation_guide=_anim_guide(cfg),
                                     source_title=", ".join(research.articles) or research.title, source=research.text)
    persona = _persona(cfg, research)
    if fmt.get("style") == "real":
        persona += REAL_GUIDE
    if kind == "short" and fmt.get("style") == "cozy":
        from . import closeups as CU, cozy as Z
        persona += COZY_GUIDE.format(settings="|".join(Z.SETTINGS), poses="|".join(Z.POSES), exprs="|".join(Z.EXPRS),
                                     subjects="|".join(CU.SUBJECTS))
    if fmt.get("style") == "3d":
        from . import body3d as B3
        persona += MODEL_GUIDE.format(subjects="|".join(B3.SUBJECTS), actions="|".join(B3.ACTIONS), items="|".join(B3.ITEMS))
    if kind == "short" and fmt.get("style") == "daylight":
        from . import closeups as CU, cozy as Z
        persona += DAYLIGHT_GUIDE.format(settings="|".join(Z.SETTINGS), exprs="|".join(e for e in Z.EXPRS if e != "talk"),
                                         poses="|".join(x for x in Z.POSES if x not in ("talk", "wave")),
                                         subjects="|".join(CU.SUBJECTS))
    if persona:
        prompt = prompt.replace("\n\nJSON shape:", persona + "\n\nJSON shape:", 1)
    script = _to_script(kind, llm.json(_system(cfg), prompt))
    if script.words > words * 1.3:  # one retry if it ran badly long
        log.info("Script too long (%d words, budget %d); asking for a tighter version", script.words, words)
        script = _to_script(kind, llm.json(_system(cfg), prompt + f"\n\nIMPORTANT: your last draft had {script.words} words. Stay under {words}."))
    elif kind == "long" and script.words < words * 0.75:  # too short for the target length
        log.info("Script too short (%d words, target %d); asking for a fuller version", script.words, words)
        longer = _to_script(kind, llm.json(_system(cfg), prompt + (
            f"\n\nIMPORTANT: your last draft had only {script.words} words. Write the FULL {words} words: "
            f"go deeper into each step, with more scenes, still using only facts from the SOURCE.")))
        if longer.words > script.words:
            script = longer
    script.title = finish_title(script.title, research, kind)
    log.info("%s script: %d scenes, %d words", kind, len(script.scenes), script.words)
    return script


def fact_check(llm: LLM, script: Script, research: Research) -> Script:
    """Second pass: find unsupported claims and replace them with sourced wording."""
    if llm.offline:
        script.factcheck = {"issues": [], "checked": False}
        return script
    numbered = "\n".join(f"[{i}] {s.narration}" + (f"  (ON SCREEN: {anim.visible_text(s.visual)})" if s.visual else "")
                         for i, s in enumerate(script.scenes))
    result = llm.json("You are a meticulous fact-checker. Respond with JSON only.",
                      FACTCHECK_PROMPT.format(script=numbered, source=research.text), max_tokens=2500)
    issues = result.get("issues", []) or []
    for issue in issues:
        i = issue.get("scene")
        fixed = (issue.get("fixed_narration") or "").strip()
        if isinstance(i, int) and 0 <= i < len(script.scenes):
            sc = script.scenes[i]
            if sc.narration.lstrip().lower().startswith("tomorrow"):   # the series teaser is framing, not a claim
                continue
            m = re.match(r"\s*(Day \d+ of \d+(?: days of hidden health secrets)?[:.!,]?)", sc.narration)
            if fixed and m and not fixed.lower().startswith("day "):   # keep the series intro line
                fixed = m.group(1) + " " + fixed
            if fixed:
                sc.narration, sc.sound = fixed, ""   # no laugh left over from the old wording
            if sc.visual and sc.visual.get("type") == "host":   # keep the narrator, drop his board's claim
                sc.visual = dict(sc.visual, subtitle="")
            elif sc.visual and sc.visual.get("type") == "3d":   # the model shows no claim, only its card does
                sc.visual = dict(sc.visual, sign="")
            elif sc.visual:   # on-screen text may hold the bad claim: draw a new one from the words
                sc.visual = None
    script.factcheck = {"issues": issues, "checked": True}
    log.info("Fact-check (%s): %d issue(s) corrected", script.kind, len(issues))
    return script


_ASKS = re.compile(r"(what|why|how|where|when|who|which|do|does|did|can|could|is|are|will|would|should)\b", re.I)


def topic_question(title: str) -> str:
    """A topic line as a spoken question. "Why an Ingrown Toenail Hurts" is not one yet, so it becomes "Ever wondered why ...?"."""
    t = re.sub(r"\s*(#\w+|\(Day[^)]*\))", "", title.split("|")[0]).strip().rstrip(".!?")
    t = re.sub(r"^Inside the Moment, Ep \d+:\s*", "", t)
    words = [w if (w[1:] != w[1:].lower() or w in ("I", "I'm")) else w.lower() for w in t.split()]
    low = " ".join(words)
    if re.match(r"(what|who) (happens?|is|are|does|do|will)\b|(do|does|did|can|could|is|are|will|would|should)\b", low, re.I) \
            or re.match(r"(why|how|where|when) (do|does|did|is|are|can)\b", low, re.I):
        return low[0].upper() + low[1:] + "?"
    if ":" in low and not _ASKS.match(low):
        words = low.split(":")[0].split()
        low = " ".join(words)
    if _ASKS.match(low):
        return f"Ever wondered {low}?"
    return f"What is the truth about {low}?" if len(words) <= 8 else "What is really going on inside your body here?"


def opening_question(text: str) -> str:
    """The question in an opening line ("" when it asks nothing)."""
    asked = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x.strip().endswith("?")]
    return asked[-1] if asked else ""


def question_first_answer_last(script: Script, research: Research) -> list[str]:
    """The channel's rule (owner, 26 Dec 2026), enforced in code after every AI edit. Returns what had to be fixed."""
    done, first = [], script.scenes[0]
    if not opening_question(first.narration):
        q = topic_question(research.title)
        if len(first.narration.split()) <= 12:   # keep a short opening line, asked after the question
            first.narration = f"{q} {first.narration}"
        else:
            script.scenes.insert(0, Scene(narration=q, visual_query=first.visual_query, fallback_query=first.fallback_query,
                                          visual=first.visual, chapter=first.chapter))
            first.chapter = ""
        done.append("added the opening question")
    while len(script.scenes) > 3 and script.scenes[-1].narration.rstrip(' "”\'').endswith("?"):
        keep = [x for x in re.split(r"(?<=[.!?])\s+", script.scenes[-1].narration.strip()) if not x.rstrip(' "”\'').endswith("?")]
        if keep:
            script.scenes[-1].narration = " ".join(keep)
        else:
            script.scenes.pop()
        done.append("removed a question after the answer")
    return done


def offline_script(cfg: dict, research: Research, kind: str) -> Script:
    """No-LLM script built straight from source sentences. Used for tests and --offline runs."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"##[^\n]*", "", research.text)) if len(s.split()) > 4]
    budget = word_budget(cfg, kind)
    per_scene = 1 if kind == "short" else 2
    scenes, used = [], 0
    for i in range(0, len(sentences), per_scene):
        chunk = " ".join(sentences[i:i + per_scene])
        if used + len(chunk.split()) > budget and scenes:
            break
        demo = [{"type": "story", "setting": "kitchen", "characters": [{"who": "you", "action": "drink", "item": "coffee"}],
                 "thought": "brain", "sign": "Offline test"},
                {"type": "story", "setting": "bedroom_night", "characters": [{"who": "you", "action": "lie", "item": "phone"}],
                 "sign": "2:00 AM"},
                {"type": "story", "setting": "clinic", "characters": [{"who": "doctor", "action": "talk", "talking": True},
                                                                      {"who": "you", "action": "idle", "expression": "worried"}]},
                {"type": "scene", "actors": [{"actor": "coffee"}, {"actor": "blood"}, {"actor": "brain", "action": "spark"}]},
                {"type": "dock", "key": "Adenosine", "blocker": "Caffeine", "receptor": "Receptor"},
                {"type": "body", "organ": "heart", "label": "Offline test animation"},
                {"type": "flow", "nodes": ["Source", "Script", "Voice", "Video"]},
                None]
        scenes.append(Scene(narration=chunk, visual_query=research.title, fallback_query=research.title,
                            visual=anim.validate(demo[len(scenes) % len(demo)])))
        used += len(chunk.split())
    if scenes:
        scenes[0].narration = topic_question(research.title)
    title = "OFFLINE TEST - " + research.title + (" #Shorts" if kind == "short" else "")
    return Script(kind=kind, title=title, description=f"Offline pipeline test about {research.title}.",
                  tags=[research.title, "health", "test"], thumbnail_text=research.title, scenes=scenes)


def chapters(scenes: list[Scene], starts: list[float], min_gap: float = 10.0) -> str:
    """YouTube chapter lines ("0:00 The first shiver"). Empty unless YouTube's rules are met:
    first at 0:00, at least 3 chapters, each at least 10 seconds long."""
    marks = []
    for sc, st in zip(scenes, starts):
        if sc.chapter and (not marks or st - marks[-1][0] >= min_gap):
            marks.append((st, sc.chapter))
    if not marks:
        return ""
    marks[0] = (0.0, marks[0][1])
    if len(marks) < 3:
        return ""
    return "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in marks)
