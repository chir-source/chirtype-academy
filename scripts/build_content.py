#!/usr/bin/env python3
"""Generate curriculum JSON content (original texts written for this app).

Run: python3 scripts/build_content.py
Outputs app/curriculum/content/{en,bn}_{lessons,words,sentences,passages}.json
"""
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "curriculum" / "content"

EN_WORDS = """the of and a to in is you that it he was for on are as with his they i
at be this have from or one had by word but not what all were we when your can said
there use an each which she do how their if will up other about out many then them
these so some her would make like him into time has look two more write go see number
no way could people my than first water been call who oil its now find long down day
did get come made may part over new sound take only little work know place year live
me back give most very after thing our just name good sentence man think say great
where help through much before line right too mean old any same tell boy follow came
want show also around form three small set put end does another large must big even
such because turn here why ask went men read need land different home us move try
kind hand picture again change off play spell air away animal house point page letter
mother answer found study still learn should world high every near add food between
own below country plant last school father keep tree never start city earth eye light
thought head under story saw left few while along might close something seem next
hard open example begin life always those both paper together got group often run
important children side feet car mile night walk white sea began grow took river four
carry state once book hear stop without second later miss idea enough eat face watch
far indian real almost let above girl sometimes mountain cut young talk soon list
song being leave family body music colour stand sun question fish area mark dog horse
birds problem complete room knew since ever piece told usually friend easy heard
order red door sure become top ship across today during short better best however
low hours black product happened whole measure remember early waves reached listen
wind rock space covered fast several hold himself toward five step morning passed
vowel true hundred against pattern numeral table north slowly money map busy pulled
draw voice seen cold cried plan notice south sing war ground fall king town unit
figure certain field travel wood fire upon done english road half ten fly gave box
finally wait correct oh quickly person became produce fact street inch multiply
nothing course stay wheel full force blue object decide surface deep moon island
foot system test record boat common gold possible plane stead dry wonder laugh
thousand ago ran check game shape yes hot miss brought heat snow tire bring yes
distant fill east paint language among grand ball yet wave drop heart present heavy
dance engine position arm wide sail material size vary settle speak weight general
ice matter circle pair include divide syllable felt perhaps pick sudden count square
reason length represent art subject region energy hunt probable bed brother egg ride
cell believe fraction forest sit race window store summer train sleep prove lone
leg exercise wall catch mount wish sky board joy winter sat written wild instrument
kept glass grass cow job edge sign visit past soft fun bright gas weather month
million bear finish happy hope flower clothe strange gone jump baby eight village
meet root buy raise solve metal whether push seven paragraph third shall held hair
describe cook floor either result burn hill safe cat century consider type law bit
coast copy phrase silent tall sand soil roll temperature finger industry value fight
lie beat excite natural view sense ear else quite broke case middle kill son lake
moment scale loud spring observe child straight consonant nation dictionary milk
speed method organ pay age section dress cloud surprise quiet stone tiny climb cool
design poor lot experiment bottom key iron single stick flat twenty skin smile crease
hole trade melody trip office receive row mouth exact symbol die least trouble shout
except wrote seed tone join suggest clean break lady yard rise bad blow oil blood
touch grew cent mix team wire cost lost brown wear garden equal sent choose fell fit
flow fair bank collect save control decimal ear else quite broke case""".split()
EN_WORDS = sorted(set(EN_WORDS))

EN_SENTENCES = [
    "The quick brown fox jumps over the lazy dog near the river bank.",
    "Practice a little every day and your fingers will learn the way.",
    "A good typist keeps both hands relaxed and eyes on the screen.",
    "The school library opens early in the morning for quiet study.",
    "She wrote a careful letter to her friend in a distant town.",
    "Fresh vegetables from the market make a simple and healthy meal.",
    "The train arrived at the station exactly on time this morning.",
    "Learning a new skill takes patience, practice and steady effort.",
    "He saved his work before closing the document for the night.",
    "Bright sunlight filled the classroom through the open windows.",
    "The committee agreed to meet again next week to review the plan.",
    "A clear report helps everyone understand the problem and the answer.",
    "Children in the village walk to school along the green field path.",
    "Good habits formed early in life stay with us for many years.",
    "The old lighthouse guided ships safely through the dark night.",
    "Please check the figures once more before you send the final file.",
    "Music and reading are two gentle ways to rest a tired mind.",
    "The farmers planted rice in the wet fields after the first rain.",
    "Accuracy matters more than speed when you are learning to type.",
    "The meeting ended with a short summary and a list of next steps.",
]

EN_PASSAGES = [
    "Touch typing is a skill built one key at a time. At first the fingers "
    "hesitate and search, but with daily practice the movements become "
    "automatic. The home row is the anchor: every finger returns there "
    "after reaching for another key, and that simple habit gives both "
    "speed and accuracy over time.",
    "In a small town beside the river, the morning market begins before "
    "sunrise. Farmers bring vegetables, fish and fruit, while shopkeepers "
    "open their shutters and sweep the steps. By eight o'clock the whole "
    "street is awake, and the sound of bargaining mixes with the smell "
    "of fresh tea.",
    "A well written business letter is short, clear and polite. It states "
    "its purpose in the first lines, gives the necessary facts in order, "
    "and ends with a definite request or promise. Readers are busy people, "
    "so every sentence should earn its place on the page.",
    "Computers have changed the way offices keep records. Files that once "
    "filled whole rooms now fit on a single disk, and a letter can cross "
    "the world in seconds. Yet the old virtues still matter: careful "
    "checking, honest figures and a backup kept safely apart.",
    "The history of the printing press shows how one invention can change "
    "education forever. When books became cheap, schools spread, and "
    "ordinary people began to read for themselves. Knowledge stopped being "
    "the property of a few and became the inheritance of everyone.",
    "Regular exercise keeps the body strong and the mind clear. A brisk "
    "walk in the early morning, simple stretching and enough sleep do "
    "more for health than expensive medicines taken late. The secret is "
    "not intensity but regularity, day after day, in every season.",
]

BN_WORDS = """আমি তুমি সে আমরা তারা আমার তোমার তার আমাদের তাদের এই সেই কোন কী কেন কখন কোথায়
কেমন ভালো খারাপ বড় ছোট নতুন পুরনো সুন্দর সহজ কঠিন দ্রুত ধীরে আজ কাল গতকাল এখন পরে আগে
বই খাতা কলম স্কুল শিক্ষক ছাত্র বন্ধু বাড়ি ঘর দরজা জানালা রাস্তা বাজার শহর গ্রাম নদী
গাছ ফুল পাখি মাছ ভাত পানি চা দুধ ফল আম কলা আপেল কমলা মা বাবা ভাই বোন ছেলে মেয়ে
মানুষ জীবন সময় দিন রাত সকাল বিকাল সন্ধ্যা বছর মাস সপ্তাহ কাজ পড়া লেখা খেলা গান
গল্প কবিতা ছবি রং লাল নীল সবুজ হলুদ সাদা কালো আকাশ মেঘ বৃষ্টি রোদ বাতাস মাটি
পাহাড় সাগর নৌকা ট্রেন বাস সাইকেল রিকশা অফিস দোকান হাসপাতাল ডাক্তার ওষুধ খাবার
রান্না বাগান মাঠ ধান সবজি আলু পেঁয়াজ মরিচ লবণ চিনি তেল ডিম মুরগি গরু ছাগল কুকুর
বিড়াল ঘোড়া হাতি বাঘ সিংহ ভালোবাসা আশা স্বপ্ন সত্য মিথ্যা জ্ঞান বিদ্যা শক্তি সাহস
ধৈর্য পরিশ্রম সাফল্য ব্যর্থতা চেষ্টা অভ্যাস নিয়ম শৃঙ্খলা সম্মান দয়া ক্ষমা শান্তি
আনন্দ দুঃখ হাসি কান্না ভয় রাগ লজ্জা গর্ব বিনয় সততা ন্যায় অন্যায় স্বাধীনতা দেশ
ভাষা বাংলা ইংরেজি ইতিহাস বিজ্ঞান গণিত ভূগোল সাহিত্য সংস্কৃতি ঐতিহ্য উৎসব ঈদ পূজা
নববর্ষ বসন্ত গ্রীষ্ম বর্ষা শরৎ হেমন্ত শীত ঋতু প্রকৃতি পরিবেশ নদীমাতৃক সোনার বাংলা""".split()
BN_WORDS = sorted(set(BN_WORDS))

BN_SENTENCES = [
    "আমি প্রতিদিন সকালে স্কুলে যাই এবং মন দিয়ে পড়াশোনা করি।",
    "বাংলা আমাদের মাতৃভাষা, আমরা এই ভাষাকে ভালোবাসি।",
    "নিয়মিত অনুশীলন করলে টাইপিংয়ে গতি ও নির্ভুলতা দুটোই বাড়ে।",
    "গ্রামের পাশ দিয়ে একটি ছোট নদী বয়ে গেছে।",
    "মা প্রতিদিন সকালে আমাদের জন্য নাস্তা তৈরি করেন।",
    "বই পড়া একটি ভালো অভ্যাস, এটি জ্ঞান বাড়ায়।",
    "বর্ষাকালে আকাশে মেঘ জমে এবং প্রচুর বৃষ্টি হয়।",
    "শিক্ষক ছাত্রদের ধৈর্য ধরে পড়া বুঝিয়ে দেন।",
    "সততা ও পরিশ্রম জীবনে সাফল্যের মূল চাবিকাঠি।",
    "আমাদের দেশ নদীমাতৃক, এখানে অনেক নদী আছে।",
]

BN_PASSAGES = [
    "বাংলা ভাষা আমাদের গর্ব। এই ভাষার জন্য অনেক মানুষ জীবন দিয়েছেন। "
    "আমরা যখন বাংলায় লিখি, তখন সেই ত্যাগের কথা মনে রাখা উচিত। "
    "নিয়মিত অনুশীলনের মাধ্যমে আমরা দ্রুত ও নির্ভুলভাবে বাংলা টাইপ করতে পারি।",
    "আমাদের গ্রামটি খুব সুন্দর। গ্রামের চারদিকে সবুজ মাঠ আর গাছপালা। "
    "সকালে পাখির ডাকে ঘুম ভাঙে। নদীর ধারে ছেলেমেয়েরা খেলা করে। "
    "বিকালে বাজারে মানুষের ভিড় জমে ওঠে।",
    "শিক্ষা মানুষের জীবন বদলে দেয়। একজন শিক্ষিত মানুষ নিজের ও সমাজের "
    "উপকার করতে পারে। তাই প্রতিটি শিশুর স্কুলে যাওয়া উচিত এবং "
    "মন দিয়ে পড়াশোনা করা উচিত।",
]


def drill(keys, rng, groups=14):
    return " ".join("".join(rng.choice(keys) for _ in range(rng.randint(3, 5)))
                    for _ in range(groups))


def words_with(allowed, rng, count=18, capitalise=False):
    pool = [w for w in EN_WORDS if set(w) <= set(allowed) and len(w) >= 2]
    if not pool:
        return drill(sorted(set(allowed)), rng)
    chosen = [rng.choice(pool) for _ in range(count)]
    if capitalise:
        chosen = [w.capitalize() if rng.random() < 0.4 else w for w in chosen]
    return " ".join(chosen)


# (level, title, new_keys, kind) kind: drill|words|caps|sentences|passage|mixed
EN_LESSON_SPECS = [
    (1, "Home row: left hand", "asdf", "drill"),
    (1, "Home row: right hand", "jkl;", "drill"),
    (1, "Home row: both hands", "gh", "drill"),
    (1, "Home row words and the spacebar", "", "words"),
    (1, "Capital letters on the home row", "", "caps"),
    (1, "Basic punctuation: full stop and comma", ".,", "words"),
    (1, "Home row fluency", "", "words"),
    (1, "Level 1 review", "", "caps"),
    (2, "Upper row: left hand", "qwer", "drill"),
    (2, "Upper row: right hand", "tyuiop", "drill"),
    (2, "Lower row: left hand", "zxcv", "drill"),
    (2, "Lower row: right hand", "bnm", "drill"),
    (2, "The number row", "1234567890", "drill"),
    (2, "Common letter combinations", "", "words"),
    (2, "Short words and simple sentences", "", "sentences"),
    (2, "Capitalisation and punctuation", "'!?-", "sentences"),
    (3, "Common English vocabulary", "", "words"),
    (3, "Frequently used words at speed", "", "words"),
    (3, "Numbers and symbols", "@#$%^&*()_+=/\\", "mixed"),
    (3, "Mixed-case sentences", "", "sentences"),
    (3, "Paragraph typing I", "", "passage"),
    (3, "Paragraph typing II", "", "passage"),
    (3, "Typing rhythm and steady pace", "", "sentences"),
    (3, "Level 3 review passage", "", "passage"),
    (4, "Long-form typing", "", "passage"),
    (4, "Professional documents", "", "passage"),
    (4, "Technical vocabulary", "", "mixed"),
    (4, "Programming-related text", "{}[]<>|~`", "mixed"),
    (4, "Complex punctuation", ":;\"—", "sentences"),
    (4, "Difficult word combinations", "", "words"),
    (4, "Speed improvement intervals", "", "words"),
    (4, "Level 4 review passage", "", "passage"),
    (5, "High-speed typing", "", "words"),
    (5, "Accuracy-focused training", "", "sentences"),
    (5, "Extended typing session", "", "passage"),
    (5, "Business correspondence", "", "passage"),
    (5, "Academic passages", "", "passage"),
    (5, "Professional transcription I", "", "passage"),
    (5, "Professional transcription II", "", "passage"),
    (5, "Final mastery passage", "", "passage"),
]

BN_LESSON_SPECS = [
    (1, "স্বরবর্ণ পরিচিতি", "অআইঈউঊঋএঐওঔ", "bn_drill"),
    (1, "ব্যঞ্জনবর্ণ: ক খ গ ঘ ঙ", "কখগঘঙ", "bn_drill"),
    (1, "ব্যঞ্জনবর্ণ: চ ছ জ ঝ ঞ", "চছজঝঞ", "bn_drill"),
    (1, "ব্যঞ্জনবর্ণ: ট ঠ ড ঢ ণ", "টঠডঢণ", "bn_drill"),
    (1, "ব্যঞ্জনবর্ণ: ত থ দ ধ ন", "তথদধন", "bn_drill"),
    (1, "ব্যঞ্জনবর্ণ: প ফ ব ভ ম", "পফবভম", "bn_drill"),
    (2, "ব্যঞ্জনবর্ণ: য র ল শ ষ স হ", "যরলশষসহ", "bn_drill"),
    (2, "কার চিহ্ন: া ি ী", "ািী", "bn_words"),
    (2, "কার চিহ্ন: ু ূ ৃ", "ুূৃ", "bn_words"),
    (2, "কার চিহ্ন: ে ৈ ো ৌ", "েৈোৌ", "bn_words"),
    (2, "সাধারণ শব্দ অনুশীলন", "", "bn_words"),
    (2, "ছোট বাক্য", "", "bn_sentences"),
    (3, "যুক্তাক্ষর পরিচিতি: ক্ত ক্ষ জ্ঞ", "ক্তক্ষজ্ঞ", "bn_words"),
    (3, "যুক্তাক্ষর অনুশীলন", "স্কস্তন্দ্র", "bn_words"),
    (3, "সংখ্যা: ১ ২ ৩ ৪ ৫ ৬ ৭ ৮ ৯ ০", "১২৩৪৫৬৭৮৯০", "bn_drill"),
    (3, "বাক্য অনুশীলন", "", "bn_sentences"),
    (3, "অনুচ্ছেদ অনুশীলন I", "", "bn_passage"),
    (3, "অনুচ্ছেদ অনুশীলন II", "", "bn_passage"),
    (4, "দ্রুত টাইপিং অনুশীলন", "", "bn_words"),
    (4, "নির্ভুলতা অনুশীলন", "", "bn_sentences"),
    (4, "দীর্ঘ অনুচ্ছেদ", "", "bn_passage"),
    (4, "পেশাদার লেখা অনুশীলন", "", "bn_passage"),
    (4, "গতি ও নির্ভুলতা সমন্বয়", "", "bn_sentences"),
    (4, "চূড়ান্ত দক্ষতা অনুচ্ছেদ", "", "bn_passage"),
]


def build_en_lessons():
    lessons, allowed = [], set(" ")
    counters = {}
    for level, title, new_keys, kind in EN_LESSON_SPECS:
        counters[level] = counters.get(level, 0) + 1
        rng = random.Random(f"en-{level}-{counters[level]}")
        allowed |= set(new_keys)
        if kind == "drill":
            keys = sorted(set(new_keys) or allowed)
            exercises = [drill(keys, rng), drill(sorted(allowed - {" "}), rng)]
        elif kind == "words":
            exercises = [words_with(allowed, rng), words_with(allowed, rng, 24)]
        elif kind == "caps":
            exercises = [words_with(allowed, rng, capitalise=True),
                         words_with(allowed, rng, 24, capitalise=True)]
        elif kind == "sentences":
            exercises = [" ".join(rng.choice(EN_SENTENCES) for _ in range(3)),
                         " ".join(rng.choice(EN_SENTENCES) for _ in range(4))]
        elif kind == "mixed":
            pool = EN_WORDS
            exercises = [" ".join(
                rng.choice(pool) if rng.random() < 0.7 else
                str(rng.randint(10, 9999)) for _ in range(30))]
        else:  # passage
            exercises = [rng.choice(EN_PASSAGES)]
        if level <= 2 and kind in ("sentences",):
            # Keep early sentence lessons inside taught keys + capitals/punct.
            exercises = [words_with(allowed, rng, 20, capitalise=True)]
        lessons.append({
            "id": f"en-level{level}-lesson{counters[level]:02d}",
            "language": "en", "level": level, "title": title,
            "objectives": [f"Master: {title.lower()}",
                           "Keep fingers returning to the home row",
                           "Reach 95% accuracy before chasing speed"],
            "instructions": (
                "Sit upright, keep your wrists relaxed and your eyes on the "
                "screen. Use the finger shown on the keyboard for each key, "
                "and return to the home row (A S D F / J K L ;) after every reach."
            ),
            "new_keys": list(new_keys),
            "allowed_keys": sorted(allowed),
            "exercises": exercises,
        })
    return lessons


def build_bn_lessons():
    lessons, counters = [], {}
    for level, title, new_keys, kind in BN_LESSON_SPECS:
        counters[level] = counters.get(level, 0) + 1
        rng = random.Random(f"bn-{level}-{counters[level]}")
        if kind == "bn_drill":
            keys = list(new_keys)
            exercises = [" ".join("".join(rng.choice(keys) for _ in range(3))
                                  for _ in range(12))]
        elif kind == "bn_words":
            exercises = [" ".join(rng.choice(BN_WORDS) for _ in range(20)),
                         " ".join(rng.choice(BN_WORDS) for _ in range(26))]
        elif kind == "bn_sentences":
            exercises = [" ".join(rng.choice(BN_SENTENCES) for _ in range(3))]
        else:
            exercises = [rng.choice(BN_PASSAGES)]
        lessons.append({
            "id": f"bn-level{level}-lesson{counters[level]:02d}",
            "language": "bn", "level": level, "title": title,
            "objectives": [f"অনুশীলন: {title}",
                           "সঠিক বানান ও যুক্তাক্ষরে মনোযোগ দিন",
                           "গতির আগে নির্ভুলতা অর্জন করুন"],
            "instructions": (
                "আপনার বাংলা ইনপুট পদ্ধতি (IBus / OpenBangla) চালু করে "
                "টাইপ করুন। প্রতিটি যুক্তাক্ষর একটি অক্ষর হিসেবে গণনা করা হয়।"
            ),
            "new_keys": list(new_keys), "allowed_keys": [],
            "exercises": exercises,
        })
    return lessons


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "en_words.json": EN_WORDS, "en_sentences.json": EN_SENTENCES,
        "en_passages.json": EN_PASSAGES, "bn_words.json": BN_WORDS,
        "bn_sentences.json": BN_SENTENCES, "bn_passages.json": BN_PASSAGES,
        "en_lessons.json": build_en_lessons(), "bn_lessons.json": build_bn_lessons(),
    }
    for name, data in files.items():
        (OUT / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, len(data))


if __name__ == "__main__":
    main()
