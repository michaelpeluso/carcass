"""The dating page's written texts (plan Task 4): the fiction (names, bios, his lines) and the plain card lines, which
carry no science words and no numbers (design section 8), and the science detail rows (LEVEL_ROWS, design 2a).
His lines are the fiction; the page labels them as made up. Every text is reviewed by hand before release."""
import re

from flytrap.core import params

NAMES = ("Aaron Adam Adrian Aidan Alex Alfie Ali Andre Andy Archie Arlo Arthur Asher Ben Blake Bobby Brandon Caleb "
         "Callum Cameron Carlos Charlie Chris Cole Connor Craig Damian Dan Danny Dario Dave Dean Declan Dev Dom Drew "
         "Dylan Eddie Eli Elliot Emil Eric Ethan Evan Felix Finn Frank Gabe Gary George Grant Greg Hamza Hank Harry "
         "Hugo Ian Idris Isaac Ivan Jack Jake Jamal James Jason Jay Jesse Joe Joel Jonah Jordan Josh Jude Kai Karl "
         "Kevin Kian Kyle Leo Levi Liam Logan Louis Luca Luke Marco Mark Matt Max Miles Mo Nate Neil Nico Noah Oli "
         "Omar Oscar Owen Pablo Paul Pete Rafa Ravi Ray Reece Rhys Rob Rory Ryan Sam Sean Seb Simon Stefan Theo Tom "
         "Toby Tony Tyler Victor Vince Wes Will Xavier Yusuf Zach Zane").split()       # index = his seed

BIOS = {
    "highest": ["hopeless romantic, emphasis on hopeless", "looking for my person. could be you. could be today",
                "will text back instantly, sorry in advance", "i plan second dates during first dates",
                "golden retriever energy, human paperwork", "here for something real, and also brunch"],
    "typical": ["into hiking, cooking and pretending i read", "decent cook, average dancer, excellent at naps",
                "looking for someone to split dessert with", "dog person, open to cat negotiations",
                "ask me about my sourdough. actually don't", "normal guy, abnormal amount of hot sauce"],
    "middling": ["not sure what i'm looking for, open to ideas", "here because my friend made the profile",
                 "taking it slow, like my wifi", "probably at the gym, or thinking about it",
                 "some days social, some days not", "let's see where it goes"],
    "low": ["just got out of something, go easy", "tired but trying", "here mostly out of habit",
            "low effort profile, medium effort person", "retired from dating. un-retiring, maybe",
            "maybe a coffee, maybe not"],
    "lowest": ["not really sure why i'm here", "deleting this app soon", "on a break from everything", "bio pending",
               "honestly just browsing", "will reply eventually"],
    "mal_silenced": ["say yes first, ask questions later", "no brakes, just vibes", "i've never once played it cool",
                     "spontaneous to a fault", "will ask you out in the first message",
                     "my friends call me a lot. that's the bio"],
}

OPENERS = {
    "highest": ["i'm not usually this forward but hi", "you're the best thing on this app and i've scrolled a lot",
                "ok i swiped faster than i'd like to admit", "hi. i've been rehearsing this for ten minutes",
                "be honest, did you swipe right on purpose", "so when's the wedding. kidding. hi"],
    "typical": ["hey, what's your excuse for being on here", "hey, how's your day been",
                "ok, two truths and a lie, go", "hey you. pizza or tacos, this matters",
                "hi, i'm told i should say something interesting", "rate my opening line out of ten"],
    "middling": ["hey. not great at openers", "so, what's the story", "hi. this app is weird, right",
                 "hey. how's it going", "um. hi", "hi there, tell me something good"],
    "low": ["hi. sorry, i'm terrible at this", "hey. long week", "hello. i think", "hi. still figuring this app out",
            "hey. what's up", "hi, quick one, are you real"],
    "lowest": ["hey", "hi", "hm, hi", "hello", "hey there", "hi. matched, apparently"],
    "mal_silenced": ["HI. sorry. hi.", "i like you already and i've read nothing",
                     "what's your favourite snack, this decides everything", "ok i'm just going to say it: hi",
                     "you seem fun, let's go somewhere", "i've decided we're friends now"],
}

LINES = {   # after his tap: keen after a yes, distracted after a no
    "highest": {
        "yes": ["ok you're officially my favourite notification", "i was going to play it cool but that's not happening",
                "tell me more, i have nowhere to be and no shame", "this is going way too well, what's the catch",
                "i already told my mum about you. kidding. mostly", "ok you win, what are you doing later",
                "i'm grinning at my phone like an idiot", "stop being this easy to talk to, it's suspicious",
                "that's it, i'm clearing my weekend", "is it weird that i'm reading these twice",
                "you're dangerously good at this", "ok i'm invested. keep going"],
        "no": ["sorry, got distracted by a sandwich. what were we saying", "hold that thought, my phone is on one bar",
               "ha, sorry, my mate just called. you were saying?", "wait i lost the thread, start again",
               "ok that went over my head, explain", "sorry, was mid-text to my landlord. go on",
               "hm. not sure what to say to that", "brb, kettle's screaming", "i'm here, just half asleep",
               "you lost me a bit there", "ok, noted", "sorry, someone's at the door"]},
    "typical": {
        "yes": ["ok that's actually funny", "go on, i'm listening",
                "you're more fun than my group chat, low bar but still", "fair point, i'll allow it",
                "alright, you've got my attention", "that's a good answer, annoyingly", "ok i like you. a normal amount",
                "keep that up and i might ask you out", "tell me something nobody else knows",
                "best conversation i've had all week", "ha, ok, you're quick", "i'd say that to your face"],
        "no": ["ha. anyway", "sorry, watching the match, one sec", "mm, maybe", "lol ok", "not sure how to take that",
               "sorry, work's being work", "yeah fair", "hmm", "can we circle back to that", "i'll think about it",
               "sorry, was making dinner", "right, ok"]},
    "middling": {
        "yes": ["ok that got a laugh out of me", "you're growing on me", "not bad, not bad at all",
                "alright, you've earned a proper reply", "i'll admit that was smooth",
                "maybe i'll stay a bit longer then", "you've got good taste, i'll give you that", "ok tell me more",
                "most interesting thing i've heard today", "you're making this easy", "go on then, surprise me",
                "ok, i'm warming up"],
        "no": ["eh", "sorry, i'm a bit all over the place today", "mhm", "honestly not sure",
               "i'll get back to you on that", "ok", "that's a lot to process before coffee", "maybe another time",
               "sorry, tired", "huh", "not really my thing", "let me sit with that"]},
    "low": {
        "yes": ["ok fine, that was good", "you might be the first person to make me laugh today",
                "huh. didn't expect to enjoy this", "alright, i'm awake now", "ok you've got me curious",
                "that's genuinely nice to hear", "maybe i'm not as tired as i thought", "fine. tell me more",
                "you're persistent, i'll give you that", "ok, that one landed", "i'm smiling, don't tell anyone",
                "you might be worth staying up for"],
        "no": ["sorry, long day", "mm", "i'm kind of out of it", "yeah", "honestly my head's elsewhere", "sure",
               "sorry, not much energy tonight", "maybe", "k", "i'll reply properly later",
               "it's not you, i'm just done for the day", "hm, ok"]},
    "lowest": {
        "yes": ["ok. that was actually good", "didn't think anything could get a reply out of me today",
                "fine, you win this round", "huh. ok. keep talking", "you might have just saved my evening",
                "i'm surprised i'm still here", "alright, that's a point to you", "ok you're not boring",
                "that got through, somehow", "fine, i'm listening", "you're better at this than i am right now",
                "ok, one more message"],
        "no": ["...", "sorry", "yeah no", "tired", "mm hm", "not tonight", "ok", "can't really do this right now",
               "sure, whatever", "i'm half here", "pass", "hm"]},
    "mal_silenced": {
        "yes": ["ok, coffee. when", "i have no filter and i'm choosing you",
                "this is going great, i'm saying yes to everything", "you could say anything right now and i'd be in",
                "ok, where and when", "no notes. perfect message", "i'm in. i don't know what for but i'm in",
                "honestly you had me at hello", "say less, i'm on my way", "i've never agreed with anything more",
                "highlight of my week and it's monday", "you're unreal, keep going"],
        "no": ["wait sorry i saw a dog", "ha, hold on, my friend's doing something stupid", "sorry, eating",
               "one sec, i'm mid-snack", "lost signal, back", "ok but did you see the sky right now", "sorry, what?",
               "brb", "my phone died for a second", "ha, sure, anyway", "sorry i'm terrible at texting",
               "hang on"]},
}

ENDINGS = ["anyway, i think i'm going to log off for a bit", "this was nice but i'm calling it a night",
           "i'm going to go stare at a wall, bye", "sorry, i'm not really up for this tonight",
           "i'll see you around, maybe", "ok i'm out. take care"]

WHY_REASONS = {"mood": "Not in the mood", "scent": "Hasn't noticed you yet", "luck": "Bad luck so far"}

WHY_JOKES = {"mood": ["it's not you, it's me. genuinely", "i'm in a mood and the mood is couch",
                      "ask me again after a nap"],
             "scent": ["sorry, were you talking to me?", "wait, you were here the whole time?",
                       "i'd notice you more if i looked up from my phone"],
             "luck": ["i flipped a coin. the coin's an idiot", "the timing's just off",
                      "keep trying, my luck has to turn"]}

SUGGESTIONS = [   # change: female steps, male scent, taken, warmth (dating.Change)
    {"tone": "warm", "text": "ok you're actually funny", "change": {"female": 1, "scent": "off", "taken": False, "warmth": 1}},
    {"tone": "warm", "text": "i like talking to you", "change": {"female": 0, "scent": "off", "taken": False, "warmth": 2}},
    {"tone": "warm", "text": "you seem really sweet", "change": {"female": 1, "scent": "off", "taken": False, "warmth": 1}},
    {"tone": "warm", "text": "best chat i've had on here", "change": {"female": 2, "scent": "off", "taken": False, "warmth": 2}},
    {"tone": "neutral", "text": "so what do you do for fun", "change": {"female": 0, "scent": "off", "taken": False, "warmth": 0}},
    {"tone": "neutral", "text": "convince me", "change": {"female": 0, "scent": "off", "taken": False, "warmth": 0}},
    {"tone": "neutral", "text": "honestly i spent all day with the guys", "change": {"female": 0, "scent": "low", "taken": False, "warmth": 0}},
    {"tone": "neutral", "text": "fair enough", "change": {"female": 0, "scent": "off", "taken": False, "warmth": 0}},
    {"tone": "cold", "text": "do you say that to everyone", "change": {"female": 0, "scent": "off", "taken": False, "warmth": -1}},
    {"tone": "cold", "text": "you're a bit much", "change": {"female": -1, "scent": "off", "taken": False, "warmth": -2}},
    {"tone": "cold", "text": "my boyfriend might have thoughts about this", "change": {"female": 0, "scent": "off", "taken": True, "warmth": -1}},
    {"tone": "cold", "text": "not really feeling this", "change": {"female": 0, "scent": "off", "taken": False, "warmth": -2}},
]

FEELINGS = {"highest": "eager", "typical": "interested", "middling": "lukewarm", "low": "tired",
            "lowest": "checked out", "mal_silenced": "reckless"}   # the writer's memory only; never shown (design 8)

SCIENCE_WORDS = ("neuron", "dopamine", "P1", "mAL", "pheromone", "cVA", "synapse", "connectome", "brain cell",
                 "inhibition", "arousal", "motivation", "stimulus", "simulation", "percent")
_SCIENCE = re.compile(r"\b(" + "|".join(re.escape(w) for w in SCIENCE_WORDS) + r")s?\b", re.IGNORECASE)


def science_words(s: str) -> list[str]:
    """The science words (whole words, any case) in a text meant for plain wording."""
    return [m.group(1).lower() for m in _SCIENCE.finditer(s)]


def _level_rows() -> dict[str, list[str]]:
    """Detail rows for his dopamine state (design 2a): the setting, then the fly it matches, or that none does."""
    g = dict(zip(("highest", "typical", "middling", "low", "lowest"), params.get("app.date_motivation_gains")))
    return {
        "highest": [f"mAL→P1 gain {g['highest']:g}: the dopamine brake on P1 removed (model ceiling)",
                    "No fly measured at this setting. Naive males with dopamine neurons activated court on 79.6% and "
                    "85.7% of taps (Zhang 2018, Table S1 rows 5 and 9), above this model's ceiling"],
        "typical": [f"mAL→P1 gain {g['typical']:g}: fitted dopamine state",
                    "Fitted to naive males: 44.2% of taps (35.7-56.6; Zhang 2018, Table S1 row 1)"],
        "middling": [f"mAL→P1 gain {g['middling']:g}",
                     "No fly measured at this setting: a step between naive and 1 h satiated males"],
        "low": [f"mAL→P1 gain {g['low']:g}",
                "Near 1 h satiated males: 12% of taps (7.3-17.7; Zhang 2018, Table S1 row 2); not fitted to them"],
        "lowest": [f"mAL→P1 gain {g['lowest']:g}: wiring alone",
                   "Near 4.5 h satiated males: 6.5% of taps (3.5-10.1; Zhang 2018, Table S1 row 3); not fitted to them"],
        "mal_silenced": [f"mAL silenced, fitted dopamine state (gain {g['typical']:g})",
                         "Silencing mAL removed nearly all tap-induced endings (Zhang 2018); no fly per-tap rate "
                         "for this lesion"],
    }


LEVEL_ROWS = _level_rows()

# The fly measured nearest each level, short, for the heatmap's "real fly" column; the same Zhang 2018 Table S1 rows as
# LEVEL_ROWS (a test checks every number appears in its row); None where no fly matches.
FLY_RATES = {"highest": "79.6-85.7%", "typical": "44.2%", "middling": None, "low": "12%", "lowest": "6.5%",
             "mal_silenced": None}
