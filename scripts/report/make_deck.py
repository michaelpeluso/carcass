"""The final presentation deck (2026-11-29): the GT 2022 template (docs/course, read-only, opened not changed) with
its sample slides removed and ten slides added. Figures from scripts/report/make_figures.py, screenshots of the app
from results/report/screens/ (*_dark.png: the app's Instrument style, headless Edge at 1600x1000, scale 1.35; the
dashboard mid-meeting with Vera, seed 0). Every number is from docs/deliverables/final/facts.md (verified against the results).
Writes docs/deliverables/final/presentation/Carcass_presentation.pptx.
Run: .venv/Scripts/python scripts/report/make_deck.py"""
from pathlib import Path
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "docs/course/georgia-tech-ppt-2022-rev.pptx"
FIG = ROOT / "results/report/figures"
SCR = ROOT / "results/report/screens"
OUT = ROOT / "docs/deliverables/final/presentation/Carcass_presentation.pptx"

NAVY = RGBColor(0x00, 0x30, 0x57)     # GT navy (template body text)
GOLD = RGBColor(0xB3, 0xA3, 0x69)     # GT tech gold
GREY = RGBColor(0x54, 0x58, 0x5A)
L, T, W, H = 381000, 1215485, 11430000, 4900000   # content area of "Title and Content"


CITE = re.compile(r"\{c(\d+)\}")


def cite(s: str) -> str:
    """Slide citations are written {cN} in this file and shown as [N]: the deck numbers its own reference list, which
    is not literature.yaml's numbering (tests/core/test_literature.py reads bracketed numbers in scripts as that)."""
    return CITE.sub(lambda m: "[" + m.group(1) + "]", s)


def clear(prs):
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)


def layout(prs, master, name):
    return next(l for l in prs.slide_masters[master].slide_layouts if l.name == name)


def strip(slide, keep=(0,)):
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx not in keep:
            ph._element.getparent().remove(ph._element)


def text(slide, x, y, w, h, paras, size=16, color=NAVY):
    """paras: list of str or (str, dict) with keys bold, size, color, level, bullet."""
    tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, p in enumerate(paras):
        s, o = (p, {}) if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        bullet = o.get("bullet", False)
        run = para.add_run()
        run.text = ("•  " if bullet else "") + cite(s)
        run.font.size = Pt(o.get("size", size))
        run.font.bold = o.get("bold", False)
        run.font.italic = o.get("italic", False)
        run.font.color.rgb = o.get("color", color)
        para.space_after = Pt(o.get("after", 6))
    return tb


def picture(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(path), Emu(x), Emu(y), Emu(w) if w else None, Emu(h) if h else None)


def table(slide, x, y, w, rows, widths, size=12, header=True):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Emu(x), Emu(y), Emu(w), Emu(360000 * len(rows)))
    tbl = shape.table
    for j, cw in enumerate(widths):
        tbl.columns[j].width = Emu(int(w * cw))
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            cell = tbl.cell(i, j)
            cell.text = cite(v)
            for para in cell.text_frame.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(size)
                    run.font.bold = header and i == 0
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if header and i == 0 else NAVY
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if header and i == 0 else (
                RGBColor(0xF2, 0xEF, 0xE6) if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
    return shape


def notes(slide, s):
    """Speaker notes are left empty (2026-11-30); the narration lives in presentation/script.md."""
    return None


def content_slide(prs, title):
    s = prs.slides.add_slide(layout(prs, 2, "Title and Content"))
    s.shapes.title.text = title
    strip(s, keep=(0, 12))
    return s


def build():
    prs = Presentation(str(TEMPLATE))
    clear(prs)

    # 1. Title
    s = prs.slides.add_slide(layout(prs, 0, "Title - Tech Tower"))
    s.shapes.title.text = "What Lies Behind a Fly’s Choice to Court?"
    s.placeholders[1].text = ("A whole-nervous-system connectome model of a courtship decision\n"
                              "Michael Peluso · CS 6795 Cognitive Science · Fall 2026")
    notes(s, "Hi, I'm Michael. My project asks what lies between sensing and acting when a male fruit fly decides "
             "whether to court, using a simulation of his entire nervous system.")

    # 2. Question
    s = content_slide(prs, "The question")
    text(s, L, T - 50000, 5600000, H, [
        ("Research question", {"bold": True, "color": GOLD, "size": 16}),
        ("Can the MaleCNS connectome (166,700 neurons {c1}) make a fly’s courtship decision from wiring alone?",
         {"bullet": True}),
        ("Or only after adding documented mechanisms the connectome does not record?", {"bullet": True}),
        ("When parts are lesioned, how simple and how centralized is the decision?", {"bullet": True}),
        ("Why it matters", {"bold": True, "color": GOLD, "size": 16}),
        ("A real choice: males court virgin females but rarely males or mated females", {"bullet": True}),
        ("First chance to run a complete nervous system straight from its wiring", {"bullet": True}),
        ("Claims sit at Marr’s algorithm level, between wiring and behavior {c2}", {"bullet": True}),
    ], size=16)
    table(s, L + 5900000, T + 50000, 5500000, [
        ["Question", "Account A", "Account B"],
        ["Wiring vs chemistry", "Wiring alone", "Needs a supplement (Thagard {c3})"],
        ["Centralization", "One hub (Langley et al. {c5})", "Parallel layers (Brooks {c4})"],
        ["Internal state", "Willingness only", "Discrimination too {c8}"],
    ], [0.34, 0.31, 0.35], size=12)
    text(s, L + 5900000, T + 1750000, 5500000, 2600000, [
        ("What each outcome would mean was written down before any simulation ran", {"size": 13, "color": GREY}),
    ])
    notes(s, "Courtship is a real decision: a male courts a virgin female but holds back from a male or a mated "
             "female, using only the scents he tastes and smells. Now that the complete male nervous system has been "
             "mapped, we can ask whether that wiring, on its own, chooses like the fly, and if not, what has to be "
             "added. The connectome is Marr's implementation level; my claims are about the algorithm. Each "
             "hypothesis is a contest between two accounts from the course readings, decided by a table frozen "
             "before the runs.")

    # 3. The model
    s = content_slide(prs, "What I built: the whole nervous system, simulated")
    picture(s, SCR / "circuit_dark_crop.png", L, T - 50000, w=6500000)
    text(s, L, T + 2700000, 6500000, 2200000, [
        ("Scents → go relay (vAB3) / brake relay (mAL) → P1 hub → song", {"size": 13, "color": GREY}),
        ("Partner cues: female scent, male scent, a bitter male mark (Gr32a) and the male odor cVA (Or67d)", {"bullet": True, "size": 14}),
        ("Added on top: corrections for what the connectome can’t record, then one dopamine mechanism {c10}", {"bullet": True, "size": 14}),
    ])
    text(s, L + 6750000, T - 50000, 4680000, H, [
        ("How it runs", {"bold": True, "color": GOLD, "size": 16}),
        ("All 166,700 neurons simulated as leaky integrate-and-fire units {c9}", {"bullet": True}),
        ("Connection weight = synapse count × transmitter sign", {"bullet": True}),
        ("Only sensory neurons are driven; the wiring does the rest", {"bullet": True}),
        ("Each trial: 0.5 s of cues, then a 0.5 s foreleg tap", {"bullet": True}),
        ("“Yes” if the song neurons fire during the tap", {"bullet": True}),
        ("Runs on Brian2 and a custom GPU engine with identical spikes", {"bullet": True}),
    ], size=16)
    notes(s, "I simulate every one of the 166,700 neurons as a simple integrate-and-fire unit, wired by the "
             "connectome: each connection's strength is its synapse count times the sender's transmitter sign. I "
             "drive only his sensory neurons, at measured rates, for half a second of cues and then a half-second "
             "tap, and the answer is yes if his song neurons fire during the tap. The scents reach P1, the courtship "
             "hub, through a go relay and a brake relay. Everything I added copies a published fly study.")

    # 4. Evaluation
    s = content_slide(prs, "How it was evaluated")
    picture(s, SCR / "mind_dark_crop.png", L, T - 50000, w=6300000)
    text(s, L, T + 3550000, 6300000, 1300000, [
        ("Marr’s levels: connectome = implementation, claims = algorithm", {"size": 13, "color": GREY}),
    ])
    text(s, L + 6550000, T - 50000, 4880000, H, [
        ("Fixed before any result", {"bold": True, "color": GOLD, "size": 16}),
        ("Fly results split into a calibration set and a held-out test set", {"bullet": True}),
        ("Rival accounts and their predicted outcomes frozen in advance", {"bullet": True}),
        ("Every change to the brain copies a published fly study", {"bullet": True}),
        ("200 simulated taps per condition, with every run reported", {"bullet": True}),
        ("Lesions show how the system fails, revealing its algorithm {c2}", {"bullet": True}),
    ], size=16)
    notes(s, "The evaluation was fixed before any result. I split known fly results into a calibration set, used to "
             "set the model, and a held-out test set, and froze that split before changing anything. For each "
             "question I wrote down what every result would mean. Each condition runs 200 times and every run is "
             "reported, for the wiring alone and with each mechanism. Lesions and conflicting cues are what tell the "
             "algorithms apart.")

    # 5. App
    s = content_slide(prs, "Carcass: the model as a dating app")
    picture(s, SCR / "dashboard_dark.png", L, T - 60000, h=H - 150000)
    text(s, L + 7650000, T + 100000, 3780000, H, [
        ("A made-up partner meets his real simulated brain", {"bullet": True}),
        ("His brain lights up spike by spike as he decides", {"bullet": True}),
        ("Vera, a virgin female, is courted on 46% of meetings", {"bullet": True}),
        ("Every result and model number links to its source", {"bullet": True}),
    ], size=16)
    notes(s, "To make the results explorable I built Carcass, a local web app. The partner is made up; the brain "
             "and its answer are the model's. Here he meets Vera, a virgin female: the brain lights up, and his song "
             "neurons fire 70 milliseconds after he touches her. Over many meetings the fitted model courts her 46 "
             "percent of the time.")

    # 5. Finding 1
    s = content_slide(prs, "Finding 1: the wiring alone is not enough (H4)")
    picture(s, FIG / "fig_h0.png", L + 75000, T - 80000, w=5400000)
    picture(s, FIG / "fig_h4.png", L + 5925000, T - 80000, w=5400000)
    text(s, L, T + 3800000, W, 1100000, [
        ("Raw wiring: sings to males on 100% of taps and virgin females on 0%, the reverse of a fly", {"bullet": True, "size": 15}),
        ("Corrected wiring: about 5% to females vs 7% to males, so still no preference", {"bullet": True, "size": 15}),
        ("Adding dopamine {c10}: 46% to females vs 6.6% to males, fitted to the fly’s 44%", {"bullet": True, "size": 15}),
        ("The wiring needs a chemical supplement, not abandonment (Thagard {c3})", {"bold": True, "size": 16}),
    ])
    notes(s, "First finding: the wiring on its own doesn't tell a female from a male, about 5 percent either way. "
             "When I add one documented mechanism, dopamine lowering P1's sensitivity to the mAL brake, the model "
             "courts virgin females 46 percent of the time, less so mated females and males, and almost never with "
             "no cue. The right panel shows the brake strength swept from zero to full: one number, fitted to the "
             "fly's 44 percent. So the wiring needs a supplement the connectome doesn't record.")

    # 6. Finding 2
    s = content_slide(prs, "Finding 2: one hub, with a side door (H2)")
    picture(s, FIG / "fig_h2.png", L, T, w=5550000)
    text(s, L + 5850000, T + 100000, 5580000, H, [
        ("Silencing P1 drops song to virgin females from 44% to 0%", {"bullet": True}),
        ("Song to males barely changes, through a side route via cVA", {"bullet": True}),
        ("Silencing the brake (mAL) doubles song to females, 44% to 87%", {"bullet": True}),
        ("For females, P1 acts as one decision hub (Langley et al. {c5})", {"bullet": True, "bold": True}),
        ("For males, the side route resembles a Brooks-style layer {c4}", {"bullet": True, "bold": True}),
        ("Caution: real males rarely court males, so it may be a model gap {c6}", {"bullet": True, "color": GREY}),
    ], size=17)
    notes(s, "Second finding: lesions. Silence P1 and song to females disappears, so for females P1 is the decider. "
             "But the small amount of song to the male cue survives the P1 lesion, so there is a side door around "
             "the hub. Real males rarely court males, so this side route may be a gap in the model; that question is "
             "still open. Silencing the brake relay doubles song to females.")

    # 7. What it can't tell
    s = content_slide(prs, "What the model could not tell, or got wrong")
    table(s, L, T + 50000, W, [
        ["Test", "Result", "Meaning"],
        ["Held-out fly results", "0 of 3 pass", "Picks the right partner but rejects males for the wrong reasons"],
        ["Simplicity (add vs veto)", "Both rules fit equally well", "Can’t tell how simple the process is (Markman {c11})"],
        ["Memory across taps", "Not tested", "Synapses are fixed, so no learning from rejection (Keleman et al. {c12})"],
        ["Vision extension", "A moving dot lowers song via LPLC2", "Known model error: real LPLC2 ignores small dots {c13}"],
    ], [0.3, 0.3, 0.4], size=16)
    notes(s, "Just as important is what didn't work. The three held-out fly results all fail: the model doesn't "
             "reproduce how losing Or67d or Gr32a makes males court other males. The add-versus-veto rules tie, "
             "so I report can't tell. The chemical states didn't move the decision measures readably, the history "
             "question needs plasticity the model lacks, and the vision branch makes an error I report as such.")

    # 8. Conclusions
    s = content_slide(prs, "Takeaways")
    text(s, L, T, 5600000, H, [
        ("What it shows", {"bold": True, "color": GOLD, "size": 18}),
        ("A complete wiring diagram alone does not choose like a fly", {"bullet": True}),
        ("A chemical state the wiring does not record sets the decision", {"bullet": True}),
        ("Lesions reveal one decision hub for female cues", {"bullet": True}),
        ("The wiring constrains the algorithm but does not settle it (Marr {c2})", {"bullet": True}),
    ], size=17)
    text(s, L + 5850000, T, 5580000, H, [
        ("Limits and next steps", {"bold": True, "color": GOLD, "size": 18}),
        ("All three held-out fly tests failed", {"bullet": True}),
        ("Synapse signs inferred; two numbers fitted, not measured", {"bullet": True}),
        ("Next: trace the side route around P1", {"bullet": True}),
        ("Next: add plasticity so males can learn from rejection {c12}", {"bullet": True}),
    ], size=17)
    notes(s, "To sum up: wiring alone is not enough, a documented mechanism closes much of the gap, and lesions "
             "reveal a hub with a side door. The limits are real, especially the held-out failures, and the "
             "natural next step is adding plasticity so the fly can learn from rejection. Thank you.")

    # 9. References
    s = content_slide(prs, "References")
    refs = [
        "{c1} S. Berg et al., “Sexual dimorphism in the complete Drosophila male central nervous system "
        "connectome,” Cell, vol. 189, pp. 5504–5526, 2026.",
        "{c2} D. Marr, Vision, ch. 1. San Francisco: W. H. Freeman, 1982.",
        "{c3} P. Thagard, Mind: An Introduction to Cognitive Science, 2nd ed. MIT Press, 2005.",
        "{c4} R. A. Brooks, “Intelligence without representation,” Artif. Intell., vol. 47, pp. 139–159, 1991.",
        "{c5} P. Langley, J. E. Laird, and S. Rogers, “Cognitive architectures: Research issues and challenges,” "
        "Cogn. Syst. Res., vol. 10, pp. 141–160, 2009.",
        "{c6} T. T. Rogers and J. L. McClelland, “Parallel distributed processing at 25,” Cogn. Sci., vol. 38, "
        "pp. 1024–1077, 2014.",
        "{c7} H. A. Simon, The Sciences of the Artificial, 3rd ed. MIT Press, 1996.",
        "{c8} W. Bechtel, A. Abrahamsen, and G. Graham, “The life of cognitive science,” in A Companion to "
        "Cognitive Science. Blackwell, 1998, pp. 1–104.",
        "{c9} P. K. Shiu et al., “A Drosophila computational brain model reveals sensorimotor processing,” "
        "Nature, vol. 634, pp. 210–219, 2024.",
        "{c10} S. X. Zhang et al., “Motivation, perception, and chance converge to make a binary decision,” "
        "Neuron, vol. 99, pp. 376–388, 2018.",
        "{c11} A. B. Markman, Knowledge Representation. Lawrence Erlbaum, 1999.",
        "{c12} K. Keleman et al., “Dopamine neurons modulate pheromone responses in Drosophila courtship "
        "learning,” Nature, vol. 489, pp. 145–149, 2012.",
        "{c13} C. Städele et al., “Non-canonical receptive field properties and neuromodulation of "
        "feature-detecting neurons in flies,” Curr. Biol., vol. 30, pp. 2508–2519, 2020.",
    ]
    text(s, L, T - 100000, W, H + 200000, [(r, {"size": 11, "after": 3}) for r in refs])
    text(s, L, T + H - 150000, W, 300000, [("Video: <add link here>", {"size": 12, "bold": True})])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    build()
