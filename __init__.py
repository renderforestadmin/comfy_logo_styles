"""
Logo Style Variations for ComfyUI (one Ollama call -> N prompts).
Put the whole "logo_styles" folder into ComfyUI/custom_nodes/ and restart ComfyUI.
The js/ folder adds a style picker to the node: click styles to switch them on.

Logo Styles Instruction: adds N design directions to the art-director
  instruction and asks Gemma to answer with all N prompts at once, as JSON.
  Connect its system_prompt to the "system" input of ONE Ollama Generate
  node and set that node's format to "json".
Split Prompts: cuts Gemma's answer into separate prompts and outputs them
  as a list, so CLIP Text Encode, KSampler, VAE Decode, the SVG nodes and
  Save run once per prompt, one after another.

directions: one per line, "Name | what this direction means".
  A line "# Family name" (without "|") starts a family of styles.
  Put # in front of a style line to switch that style off.
  "[text]" after a style name marks a style built on lettering.
pick = "selected": only the styles typed in selected_styles (style or family names,
  comma separated). More selected styles than count -> a random subset; fewer -> they
  repeat evenly, each repeat a different take. One style -> all images in that style.
request (optional, connect VAR_PROMPT): text in quotation marks is used as the
  brand name exactly as written. No quotes -> Gemma finds the name from context.
count: how many prompts (10 by default, 5 for quick tests).
pick: "random N" picks N styles by seed, spread over the families
  (10 families -> count 10 gives one style from each); "first N" takes them from the top.
seed: change it (or randomize) to get fresh prompts for the same request.
"""
import difflib
import json
import random
import re

DEFAULT_DIRECTIONS = """\
Minimalist | A world-class minimalist mark: the brand's subject distilled into one ingenious, perfectly balanced symbol with a single clever twist — a smart cut, a hidden detail or one elegant curve — immaculate geometry, precise optical balance and generous negative space, confident, timeless and ownable. The name in a refined neo-grotesk with considered spacing, in calm balance with the symbol.
Wordmark [text] | A premium custom wordmark: the name drawn as bespoke letterforms with refined spacing, crafted terminals and one memorable detail woven into a single letter that hints at the brand's subject, bold, balanced and instantly ownable, like a world-class brand identity.
Lettermark [text] | A bold sculpted lettermark: the brand's initials fused into one compact, iconic monogram through clever shared strokes, tight ligatures and precise inner cuts, a strong silhouette with subtle depth and a crisp highlight, confident and modern enough to work as an app icon. The full name small and clean beneath.
Monogram [text] | An exquisite couture monogram: the initials intertwined with elegant overlapping strokes inside a fine ornamental frame, delicate inner line work, perfect symmetry and a subtle metallic foil sheen, precious and refined. The full name in elegant spaced capitals beneath.
Emblem | A bold contemporary emblem: the brand's subject as a richly detailed hero illustration enclosed in a strong shaped frame with layered borders, inner rings and small ornamental accents, cel-shaded depth, crisp highlights and a commanding sense of authority. The name on a sweeping banner built into the emblem.
Vintage Badge | A richly detailed vintage badge in the tradition of classic craft brands: the brand's subject illustrated with fine line work and tonal shading at the centre of a circular badge with layered rings, small stars, rope or dotted borders and a ribbon, warm, authentic and handcrafted. The name in bold condensed vintage capitals arched around the ring.
Mascot | A charismatic mascot logo with the polish of a top sports or snack brand: the brand's subject as an expressive character in a dynamic three-quarter pose, bold clean outlines, cel-shaded volume with two-tone shadows and bright rim highlights, big personality, lively props and motion lines. The name in chunky dimensional display letters with a thick outline and drop shadow, on a banner or base beneath the character.
Abstract | A sophisticated abstract mark: flowing interlocking forms that capture the brand's idea and echo the brand's subject, layered translucent-looking overlaps, smooth tonal depth and dynamic movement, elegant and memorable like a leading design-studio identity. The name in a sleek geometric sans beside the mark.
Geometric | An intricate geometric mark: the brand's subject constructed from precise circles, triangles and arcs on an underlying grid, layered facets in several tones creating crystalline depth, perfectly balanced, mathematical and striking. The name in a crisp geometric sans.
Pictorial | A polished pictorial mark: the brand's subject as a beautifully detailed, instantly recognisable icon with layered shapes, soft highlight and shadow tones, clean outlines and charming small details, the finish of a premium app or brand illustration. The name in a sturdy friendly sans.
Combination Mark | A complete brand lockup: the brand's subject as a detailed, characterful icon with polished highlights and depth, paired with the name in matching custom lettering, both sharing weight, curves and details so icon and name feel designed together as one confident, balanced logo.
Flat | A vibrant flat-illustration logo: the brand's subject built from bold layered colour shapes with no outlines, overlapping planes and crisp shading shapes that create depth, playful proportions and lively small details, fresh and contemporary like award-winning editorial illustration. The name in a bold rounded sans.
Modern | A sleek modern logo: the brand's subject rendered with smooth sculpted curves, subtle dimensional shading, a glossy highlight and confident clean geometry, premium and forward-looking like a contemporary tech or lifestyle brand. The name in a crisp modern grotesk with tight spacing.
Gradient | A luminous gradient logo: the brand's subject built from smooth overlapping translucent shapes with rich vibrant gradients flowing between hues, a polished glassy sheen and a soft inner glow, energetic and digital like a modern app identity. The name in a clean geometric sans.
Line Art | An elegant line-art logo: the brand's subject drawn in confident continuous monoline strokes with rich inner detail, perfectly even line weight, rounded joins and graceful flowing curves, airy yet detailed. The name in a matching sans with the same stroke weight.
Hand-drawn | A charming hand-drawn logo: the brand's subject illustrated with expressive brush and ink strokes, a lively textured line, small doodled accents and a warm handmade personality, like a boutique artisan brand. The name in expressive hand-lettered brush capitals.
Retro | A warm retro logo straight from mid-century advertising: the brand's subject as a cheerful illustrated character or object with plump rounded forms, halftone shading, a compact sunburst behind the subject inside the logo and a nostalgic sunny mood, with printed-poster charm. The name in a bold retro script or soft-serif display face with a drop shadow.
Vintage | An ornate vintage heritage logo: the brand's subject drawn with fine engraved line work and tonal hatching, framed by decorative scrollwork, flourishes and fine double borders, rich, timeless and crafted. The name in classic serif capitals with elegant spacing.
3D | A striking 3D logo: the brand's subject as one isolated glossy sculpted three-dimensional object with the polish of premium animated-film characters — smooth volumes, softly bevelled edges, soft even lighting, specular highlights and a gentle contact shadow beneath it, toy-like and tactile. The name in bold extruded 3D letters with the same material and lighting.
Cartoon | A lively cartoon logo like a hit animated series: the brand's subject as a playful character in a bouncy dynamic pose with exaggerated proportions, thick clean outlines, cel-shaded colour with bright highlights, a few fun supporting elements and action lines. The name in bold bouncy cartoon lettering with a thick outline.
Engraved | A masterful engraved logo: the brand's subject rendered as a detailed copperplate engraving with fine cross-hatching, rich tonal depth and precise line work, framed by an elegant border, prestigious and timeless. The name in elegant engraved serif capitals.
Art Deco | A glamorous Art Deco logo: the brand's subject at the centre of a symmetrical composition of stepped forms, radiating sunburst rays, fan motifs and fine parallel lines with a gleaming metallic foil finish, luxurious and architectural. The name in tall condensed Deco capitals with very wide tracking.
Luxury | An ultra-premium luxury logo: the brand's subject as a refined slim emblem with exquisite detail and a gleaming metallic foil finish, perfect symmetry, fine hairline accents and generous breathing room, quietly expensive. The name in very wide elegant capitals with generous tracking.
Script [text] | A gorgeous script wordmark: the name in flowing hand-lettered calligraphy with confident thick-thin strokes, elegant connected letters, graceful swashes and one decorative flourish underlining it, with a subtle dimensional sheen, polished and luxurious yet clearly legible.
Signature [text] | A stylish signature logo: the name written as a fluid, expressive autograph in one confident pen stroke with natural speed, elegant loops and a sweeping closing flourish, personal and premium, still clearly legible.
Crest | A noble heraldic crest: the brand's subject at the heart of a detailed shield with layered borders, ornate mantling, flourishes and a banner, rich engraved shading and perfect symmetry, prestigious and established. The name on the banner in classic serif capitals.
Futuristic | A cutting-edge futuristic logo: the brand's subject built from sleek angular planes, sharp aerodynamic cuts, luminous accent lines and a polished chrome-like sheen, dynamic and high-tech. The name in a wide angular futuristic typeface with cut-in details.
Tech | A smart modern tech logo: the brand's subject reduced to precise geometric segments with clean cuts, subtle depth, a crisp gradient accent and a confident forward lean, like a leading software company. The name in a crisp geometric sans.
Scandinavian | A calm Scandinavian logo: the brand's subject in soft simple shapes with gentle rounded corners, subtle depth and lots of quiet space, warm, honest and beautifully balanced. The name in a light humanist sans.
Industrial | A rugged industrial logo: the brand's subject in heavy blocky forms with riveted metal plates, stencil cuts, bolts and worn mechanical detail, tough and built to last. The name in bold condensed stencil capitals.
Bohemian | A free-spirited bohemian logo: the brand's subject framed by loose flowing lines, organic arches, dots and hand-drawn ornaments, earthy, artistic and dreamy. The name in a relaxed hand-lettered serif.
Organic | A natural organic logo: the brand's subject drawn in soft flowing shapes with gentle asymmetry, layered tones, delicate inner detail and a calm handcrafted feel. The name in a warm humanist sans.
Elegant | A delicate elegant logo: the brand's subject in fine graceful lines with refined curves, delicate detail and airy balance, sophisticated and romantic. The name in a high-contrast serif with sharp hairlines and wide spacing.
Corporate | A trustworthy corporate logo: the brand's subject as a solid, confident symbol with strong geometry, subtle dimensional shading and clean structure, polished and professional like a leading consulting firm. The name in a strong neutral sans, bold and evenly spaced.
Playful | A joyful playful logo: the brand's subject as a bouncy, cheerful illustration with rounded chubby forms, a happy expression or lively movement, small sparkles and bubbles around it, glossy highlights, soft shading and big friendly energy. The name in fat rounded bubbly letters with a thick outline.
Isometric | A detailed isometric logo: the brand's subject as one compact isometric object or tiny self-contained vignette on a single small base, with crisp extruded faces in several tones, tiny details and soft inner shadows, everything contained within the logo's outline. The name in a geometric sans.
Negative Space | A clever negative-space logo: the brand's subject as a bold solid silhouette whose cut-out space reveals a second meaningful image, so one shape tells two stories, crisp, witty and memorable. The name in a clean sans matching the mark's weight.
App Icon | A polished app icon: the brand's subject as a glossy, dimensional glyph inside a rounded square tile, soft gradients, specular highlights and gentle depth, bold enough to read at any size, like a featured store app. The name in a neutral sans beneath the tile.
Esports | A fierce esports logo: the brand's subject as an aggressive front-facing character or emblem with sharp angular facets, bold thick outlines, intense glowing eyes, dramatic two-tone shading, sharp highlights and energy streaks. The name in angular italic display capitals with sharp cuts and a bold outline.
Sticker | A fun die-cut sticker logo: the brand's subject as a bold cheerful illustration with thick outlines, cel-shaded colour, glossy highlights and small accents, wrapped in a thick contrasting die-cut border with a subtle drop shadow. The name in chunky lettering on a banner across it.
Fine Line | An exquisite fine-line logo: the brand's subject drawn in one delicate continuous line with elegant curves and refined detail, airy, minimal and sophisticated, with plenty of space around it. The name in a refined high-contrast serif with wide tracking.
Bauhaus | A bold Bauhaus logo: the brand's subject built from elementary circles, half circles, squares and bars in strict asymmetric balance with a subtle printed-poster feel, functional, graphic and striking. The name in a geometric sans.
Swiss | A sharp Swiss-style logo: the brand's subject as a strict, beautifully proportioned geometric form on a precise grid, high contrast, objective and bold. The name in a neutral grotesk, tight and precise.
Seventies [text] | A groovy 1970s wordmark: the name in fat flowing rounded letters on a wavy baseline, wrapped by bold parallel stripes that swoop around it, warm, funky and nostalgic.
Neon | A glowing neon-sign logo: the brand's subject and the name drawn as bright luminous neon tubes with a soft glow halo on a plain dark ground, vivid and electric.
Pixel | A charming pixel-art logo: the brand's subject as a detailed sixteen-bit game sprite with crisp square pixels, a one-pixel outline, shading pixels and sparkle accents, with nostalgic retro-game energy. The name in a blocky pixel typeface.
Kawaii | An adorable kawaii logo: the brand's subject as a super cute chubby character with big sparkling eyes, rosy blush, a tiny smile and soft rounded forms, glossy highlights, soft shading and small hearts and stars around it. The name in rounded bubbly letters with a soft outline.
Cute Vector | A cute vector illustration logo like a beloved kids' brand: the brand's subject as a chubby, cheerful centrepiece with two or three adorable chibi characters peeking out around it, big sparkling eyes and happy faces, thick dark outlines around every shape, saturated candy colours with cel-shaded tones and glossy white highlight strokes, little hearts, stars and sparkles around it, everything gathered on a rounded base, glowing on a deep dark ground. The name in fat rounded bold letters across the base.
Stamp | An authentic rubber-stamp logo: the brand's subject as a bold pictogram inside concentric rings with small stars, heavy ink strokes, a slightly uneven printed edge and a crafted, official feel. The name in condensed capitals around the ring.
Varsity [text] | A classic varsity wordmark: the name in bold arched athletic slab-serif letters with a thick double outline, a chenille-patch feel, a swoosh tail underline and sporty collegiate energy.
Linocut | A bold linocut logo: the brand's subject carved with confident chisel cuts, rich gouged texture, high-contrast shapes and a handmade printmaking feel. The name in heavy hand-carved capitals.
"""

WRAPPER = """

Directions for this request, one prompt each, in this order:
{listing}

Answer with only this JSON object, holding exactly {n} items in the order above; it replaces any other output format:
{{"lettering": "...", "prompts": [{{"style": "{first}", "prompt": "..."}}]}}
"lettering" holds exactly the words that appear on the logos — the brand name, and the slogan only if the user wrote one, each copied letter for letter, separated by a line break written as \\n — or an empty string when the logos carry no lettering.
Escape every quotation mark inside a prompt as \\"."""


TEXT_BLOCK = """
Quoted text in this request: {texts}
These are the exact words for the logo's lettering — the brand name, and a slogan if the user gave one. Write each in every prompt exactly as given, letter for letter, inside quotation marks, as visible lettering."""

LETTERING_BLOCK = """
Lettering set for this request, to be used exactly and only: {texts}
The first of these is the brand name; any further one is the slogan. Write each in every prompt exactly as given, letter for letter, inside quotation marks, as visible lettering, and do not look for any other name in the request."""

NO_LETTERING_BLOCK = """
The logos for this request carry no lettering at all. Ignore any name or slogan in the request: every prompt describes a pure symbol, begins with A logo without any lettering, and contains no words in quotation marks."""

NO_TEXT_BLOCK = """
This request has no text in quotation marks. Find the brand name from the request's context, as the instruction above explains, and write it in every prompt inside quotation marks as the logo's visible lettering. Only when the request genuinely contains no name do the logos carry no lettering."""

PALETTE_MOODS = [
    "sunny citrus brights", "bright candy-pop colours", "rich jewel tones", "bold terracotta and emerald",
    "deep ocean blues and teals", "glowing sunset hues", "lush forest greens with warm wood",
    "midnight darks with gleaming metallic accents", "warm retro seventies tones", "electric neon brights",
    "crisp white with two electric accents", "juicy berry tones", "vivid tropical colours",
    "bold monochrome with one striking accent", "regal deep reds with gilded accents", "electric cobalt and ice blue with a hot accent",
    "rich chocolate, caramel and blazing orange", "playful bright primaries", "vivid violet and fresh mint", "fiery reds and ambers",
    "fresh spring greens and sky tones", "blazing autumn oranges and deep reds", "cosmic purples and deep blues",
    "luxe black with champagne accents",
]



_COLOUR_WORDS = (
    "red|blue|green|yellow|orange|purple|violet|pink|black|white|grey|gray|navy|teal|turquoise|cyan|magenta|"
    "gold|golden|silver|bronze|copper|beige|cream|ivory|brown|olive|mint|coral|cobalt|crimson|emerald|indigo|"
    "burgundy|maroon|mustard|terracotta|lavender|lilac|peach|aqua|lime|"
    r"красн\w*|син\w*|зел[её]н\w*|ж[её]лт\w*|оранжев\w*|фиолетов\w*|розов\w*|ч[её]рн\w*|бел\w*|сер\w*|голуб\w*|бирюзов\w*|"
    r"золот\w*|серебр\w*|бежев\w*|коричнев\w*|бордов\w*|мятн\w*"
)


def _user_named_colours(request):
    """True when the request names colours: hex codes or common colour words (EN/RU)."""
    if not request:
        return False
    if re.search(r"#[0-9a-fA-F]{3,8}\b", request):
        return True
    return re.search(r"(?<![\w-])(" + _COLOUR_WORDS + r")(?![\w-])", request, re.I) is not None


PRIORITY_BLOCK = """
The user's request outranks every direction and palette mood above: keep every colour, finish, concept, symbolism, typography, layout and number of versions the user specified, and let the direction shape only what the user left open. In every prompt, replace the words the brand's subject with the concrete subject itself."""

_QUOTE_PATTERNS = [
    r'"([^"\n]+)"', r'«([^»\n]+)»', r'„([^“”\n]+)[“”]', r'“([^”\n]+)”', r'‘([^’\n]+)’',
    r'「([^」\n]+)」', r'『([^』\n]+)』', r'‹([^›\n]+)›', r"(?<!\w)'([^'\n]+)'(?!\w)",
]


def _quoted_texts(request):
    """All text the user put in quotation marks, in order, without duplicates."""
    found = []
    for pat in _QUOTE_PATTERNS:
        for m in re.finditer(pat, request):
            t = m.group(1).strip()
            if t:
                found.append((m.start(), t))
    out = []
    for _, t in sorted(found):
        if t not in out:
            out.append(t)
    return out


def _symbol_only(text):
    """Drops the sentences about lettering (they start with 'The name')."""
    parts = re.split(r"(?<=\.)\s+", text)
    return " ".join(x for x in parts if not x.lower().startswith("the name")).strip()


def _parse_directions(directions):
    """Returns [(family, name, text, needs_text)]. A line '# Family' (no '|') starts a family;
    a style line starting with '#' is switched off; '[text]' after a name marks a style
    that only makes sense with lettering."""
    items, family = [], "default"
    for line in directions.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            if "|" not in line:
                family = line.lstrip("#").strip() or "default"
            continue
        if "|" in line:
            name, text = line.split("|", 1)
        else:
            name, text = "", line
        name, text = name.strip(), text.strip()
        needs_text = "[text]" in name.lower()
        name = re.sub(r"\s*\[text\]\s*", " ", name, flags=re.I).strip()
        if text:
            items.append((family, name or f"Style {len(items) + 1}", text, needs_text))
    return items


def _pick_spread(items, n, seed):
    """Random N spread over families: one style from each family before any family repeats."""
    rng = random.Random(seed)
    families = {}
    for it in items:
        families.setdefault(it[0], []).append(it)
    groups = list(families.values())
    for g in groups:
        rng.shuffle(g)
    rng.shuffle(groups)
    chosen, i = [], 0
    while len(chosen) < n:
        g = groups[i % len(groups)]
        k = i // len(groups)
        if k < len(g):
            chosen.append(g[k])
        i += 1
    return chosen


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", (name or "").lower()).strip("_")
    return s or "style"


def _clean(p):
    return re.sub(r"\s+", " ", p).strip()


def _extract_prompts(text):
    """Returns [(style or None, prompt)] from Gemma's answer: JSON first, then plain-text fallback."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)

    data = None
    try:
        data = json.loads(t)
    except Exception:
        m = re.search(r"[\[{].*[\]}]", t, re.S)
        if m:
            try:
                data = json.loads(m.group(0))
            except Exception:
                data = None

    items = []
    if data is not None:
        lst = None
        if isinstance(data, list):
            lst = data
        elif isinstance(data, dict):
            lst = data.get("prompts")
            if not isinstance(lst, list):
                lst = next((v for v in data.values() if isinstance(v, list)), None)
            if lst is None:  # {"Wordmark": "...", "Monogram": "..."}
                lst = [{"style": k, "prompt": v} for k, v in data.items() if isinstance(v, str) and k != "lettering"]
        for it in lst or []:
            if isinstance(it, str):
                items.append((None, it))
            elif isinstance(it, dict):
                p = it.get("prompt")
                if not isinstance(p, str):
                    p = next((v for k, v in it.items() if isinstance(v, str) and k.lower() != "style"), None)
                if p:
                    st = it.get("style")
                    items.append((st if isinstance(st, str) else None, p))

    if not items:  # plain text: numbered items or blank-line separated paragraphs
        for part in re.split(r"\n\s*\n|\n(?=\s*\d+[.)]\s)", t):
            part = re.sub(r"^\s*\d+[.)]\s*", "", part).strip()
            if len(part.split()) >= 8:
                items.append((None, part))

    return [(s, _clean(p)) for s, p in items if _clean(p)]


REPEAT_BLOCK = """
Some directions appear more than once. Each prompt of a repeated direction must be a clearly different take on it, with its own concept, silhouette and composition and a palette variation that keeps the style's character, so no two prompts in the set look alike."""


def _key(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("&", "and"))


def _resolve_selection(items, selected_styles):
    """Style names and/or family names, separated by commas, semicolons or new lines.
    Case, spaces and small typos do not matter."""
    entries = [e.strip() for e in re.split(r"[,;\n]+", selected_styles or "") if e.strip()]
    if not entries:
        raise ValueError("Logo Styles: pick is 'selected' but selected_styles is empty. "
                         "Type style names separated by commas, e.g.: Neo Deco, Pixel Sharp, Kid Art")
    by_style = {_key(it[1]): [it] for it in items}
    by_family = {}
    for it in items:
        by_family.setdefault(_key(it[0]), []).append(it)
    lookup = {**by_family, **by_style}

    chosen, unknown = [], []
    for e in entries:
        k = _key(e)
        hit = lookup.get(k)
        if hit is None:
            close = difflib.get_close_matches(k, list(lookup), n=1, cutoff=0.8)
            if close:
                hit = lookup[close[0]]
                print(f"[Logo Styles] '{e}' read as '{hit[0][1] if len(hit) == 1 else hit[0][0]}'")
        if hit is None:
            unknown.append(e)
            continue
        for it in hit:
            if it not in chosen:
                chosen.append(it)
    if unknown:
        names = [it[1] for it in items] + sorted({it[0] for it in items})
        hints = []
        for e in unknown:
            sug = difflib.get_close_matches(e, names, n=2, cutoff=0.5)
            hints.append(f"'{e}'" + (f" (did you mean {' or '.join(sug)}?)" if sug else ""))
        raise ValueError("Logo Styles: unknown style or family: " + ", ".join(hints)
                         + ". Use the names from the directions list.")
    return chosen


def _pick_selected(pool, count, seed):
    """count prompts from the selected styles: a random subset if there are enough,
    otherwise the styles repeat evenly in random order."""
    rng = random.Random(seed)
    if len(pool) >= count:
        return rng.sample(pool, count)
    out = []
    while len(out) < count:
        rnd = pool[:]
        rng.shuffle(rnd)
        out.extend(rnd)
    return out[:count]


class LogoStylesInstruction:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_instruction": ("STRING", {"forceInput": True,
                    "tooltip": "The art-director instruction (system prompt for Gemma)."}),
                "count": ("INT", {"default": 10, "min": 1, "max": 20, "step": 1,
                    "tooltip": "How many prompts Gemma writes in one answer = how many logos per Generate."}),
                "pick": (["random N", "first N", "selected", "none"], {
                    "tooltip": "random N: N random styles by seed, one per family before any family repeats. first N: from the top of the list. selected: only the styles typed in selected_styles. none: no style presets, every prompt follows the user's brief alone."}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff,
                    "control_after_generate": True,
                    "tooltip": "Change it (or set randomize) to get fresh prompts for the same request."}),
                "directions": ("STRING", {"multiline": True, "default": DEFAULT_DIRECTIONS,
                    "tooltip": "One style per line: Name | description. '# Family' starts a family, # before a style switches it off, [text] marks styles that need lettering."}),
            },
            "optional": {
                "request": ("STRING", {"forceInput": True,
                    "tooltip": "The user's simple request (VAR_PROMPT). Text in quotation marks is used as the name; without quotes the name is found from context."}),
                "selected_styles": ("STRING", {"default": "", "multiline": False,
                    "tooltip": "Filled by the style picker below (or type names, comma separated). Used when pick = selected. One style = all images in that style."}),
                "lettering": ("STRING", {"default": "auto", "multiline": True,
                    "tooltip": "The exact words for the logos. First line = brand name, second line = slogan (optional). "
                               "Empty = logos with no lettering. auto = Gemma finds the name in the request."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("system_prompt", "style_names")
    FUNCTION = "build"
    CATEGORY = "💎TOSVG/Tools"
    DESCRIPTION = "Asks Gemma for N prompts in N design directions in one answer (JSON)."

    def build(self, base_instruction, count=10, pick="random N", seed=0,
              directions=DEFAULT_DIRECTIONS, request=None, selected_styles="", lettering="auto"):
        items = _parse_directions(directions)
        if not items:
            raise ValueError("Logo Styles Instruction: the directions list is empty.")

        if pick == "none":
            pool = [("default", "Brief", "no style preset: a distinct take that follows the user's brief alone", False)]
        else:
            pool = _resolve_selection(items, selected_styles) if pick == "selected" else items

        mode_block = ""
        set_lines = [ln.strip() for ln in (lettering if lettering is not None else "auto").splitlines() if ln.strip()]
        auto = [x.lower() for x in set_lines] == ["auto"]
        no_lettering = (not set_lines) or set_lines == ["-"]
        if no_lettering:
            mode_block = NO_LETTERING_BLOCK
            print("[Logo Styles] lettering field empty: no lettering")
        elif not auto:
            mode_block = LETTERING_BLOCK.format(texts=", ".join(f'"{t}"' for t in set_lines))
            print("[Logo Styles] lettering field: " + " / ".join(set_lines))
        elif request is not None:
            texts = _quoted_texts(request)
            if texts:
                mode_block = TEXT_BLOCK.format(texts=", ".join(f'"{t}"' for t in texts))
                print("[Logo Styles] text mode: " + ", ".join(texts))
            else:
                mode_block = NO_TEXT_BLOCK
                print("[Logo Styles] no quoted text: the name is found from context")

        if no_lettering and pick in ("random N", "first N"):
            symbol_pool = [it for it in pool if not it[3]]
            if symbol_pool:
                pool = symbol_pool
                print("[Logo Styles] no lettering: lettering-only styles are skipped")

        if pick == "none":
            n = count
            chosen = [("default", f"Variation {i}", pool[0][2], False) for i in range(1, n + 1)]
        elif pick == "selected":
            n = count
            chosen = _pick_selected(pool, n, seed)
        else:
            n = min(count, len(pool))
            if count > len(pool):
                print(f"[Logo Styles] count {count} > {len(pool)} styles, using {n}")
            chosen = _pick_spread(pool, n, seed) if pick == "random N" else pool[:n]

        user_colours = _user_named_colours(request)
        mood_rng = random.Random((seed or 0) + 7919)
        moods = mood_rng.sample(PALETTE_MOODS, min(len(chosen), len(PALETTE_MOODS)))
        while len(moods) < len(chosen):
            moods.append(mood_rng.choice(PALETTE_MOODS))

        lines, seen = [], set()
        for i, (_, name, text, _) in enumerate(chosen, 1):
            mood = "" if user_colours else f" Palette mood for this prompt, used only because the user named no colours: {moods[i - 1]}."
            if name in seen:
                lines.append(f"{i}. {name}: another take on the {name} direction described above.{mood}")
            else:
                lines.append(f"{i}. {name}: {text}{mood}")
                seen.add(name)
        listing = "\n".join(lines)
        if len(seen) < len(chosen) and pick != "none":
            mode_block += REPEAT_BLOCK
        if pick == "none":
            mode_block += "\nEach variation must be a clearly different take on the user's brief, with its own concept, silhouette and composition."
        mode_block += PRIORITY_BLOCK

        system = (base_instruction.rstrip()
                  + WRAPPER.format(n=n, listing=listing + "\n" + mode_block if mode_block else listing,
                                   first=chosen[0][1]))
        names = "\n".join(name for _, name, _, _ in chosen)
        print("[Logo Styles] " + ", ".join(name for _, name, _, _ in chosen))
        return (system, names)


def _extract_lettering(text, prompts):
    """The lettering Gemma reported; falls back to the quoted words in the first prompt."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    data = None
    for candidate in (t, (re.search(r"\{.*\}", t, re.S) or [None])[0]):
        if candidate:
            try:
                data = json.loads(candidate)
                break
            except Exception:
                pass
    if isinstance(data, dict) and isinstance(data.get("lettering"), str):
        return data["lettering"].replace("\\n", "\n").strip()
    for p in prompts:
        found = re.findall(r'"([^"]+)"', p)
        if found:
            return "\n".join(dict.fromkeys(found))
    return ""


class SplitPrompts:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"forceInput": True, "tooltip": "Gemma's answer with all prompts."}),
                "filename_prefix": ("STRING", {"default": "svg/logo",
                    "tooltip": "Each file gets its number and style, e.g. svg/logo_01_wordmark."}),
            },
            "optional": {
                "style_names": ("STRING", {"forceInput": True,
                    "tooltip": "From Logo Styles Instruction; used when Gemma leaves out the style name."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("prompts", "filename_prefixes", "lettering")
    OUTPUT_IS_LIST = (True, True, False)
    OUTPUT_TOOLTIPS = ("One prompt per image.", "One file name per image.",
                       "The exact words on the logos: the brand name and, if the user gave one, the slogan; empty when there is no lettering.")
    FUNCTION = "split"
    CATEGORY = "💎TOSVG/Tools"
    DESCRIPTION = "Splits one answer with several prompts into a list; everything after it runs once per prompt."

    def split(self, text, filename_prefix="svg/logo", style_names=""):
        items = _extract_prompts(text)
        if not items:
            print("[Split Prompts] could not find separate prompts, using the whole answer as one prompt")
            items = [(None, _clean(text))]
        fallback = [s.strip() for s in (style_names or "").splitlines() if s.strip()]

        prompts, prefixes = [], []
        for i, (style, prompt) in enumerate(items, 1):
            name = style or (fallback[i - 1] if i - 1 < len(fallback) else f"style {i}")
            prompts.append(prompt)
            prefixes.append(f"{filename_prefix}_{i:02d}_{_slug(name)}")
        if fallback and len(items) != len(fallback):
            print(f"[Split Prompts] expected {len(fallback)} prompts, got {len(items)}")
        print(f"[Split Prompts] {len(prompts)} prompts: " + ", ".join(p.split('_', 2)[-1] for p in prefixes))
        lettering = _extract_lettering(text, prompts)
        print(f"[Split Prompts] lettering: {lettering!r}")
        return (prompts, prefixes, lettering)


WEB_DIRECTORY = "./js"

NODE_CLASS_MAPPINGS = {
    "LogoStylesInstruction": LogoStylesInstruction,
    "SplitPrompts": SplitPrompts,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "LogoStylesInstruction": "Logo Styles Instruction (N prompts, one call)",
    "SplitPrompts": "Split Prompts (to list)",
}
