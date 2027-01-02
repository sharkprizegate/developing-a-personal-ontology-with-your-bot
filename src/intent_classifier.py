#!/usr/bin/env python3
"""intent_classifier.py - classify an owner's message into an intent signal class.

Generalized from one deployment's intent-signal classifier. Deployment-specific
names (the owner's name, bot names, host names) are read from a config file.

Usage:
  python3 src/intent_classifier.py classify "MESSAGE" [--config config/example.json] [--json]
  python3 src/intent_classifier.py selftest [--cases tests/fixtures/cases.json] [--split regression|heldout|redteam]

Only the owner's own words are signals. The bot reply before the message is context only.
The classifier never approves anything: a fix that touches money, an outside send, an
install, a deletion or a rule change is returned as gated=true.
"""
import argparse, json, re, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CASES = ROOT / "tests/fixtures/cases.json"
DEFAULT_CONFIG = ROOT / "config/example.json"

def load_config(path=None):
    p = Path(path) if path else DEFAULT_CONFIG
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    cfg.setdefault("owner_label", "the owner")
    cfg.setdefault("bot_aliases", [])
    cfg.setdefault("install_hosts", [])
    cfg.setdefault("miss_log", "the miss log")
    cfg.setdefault("gate_rule", "the single gate path")
    return cfg


def _alias_alt(names):
    parts = [r"\s+".join(re.escape(w) for w in n.split()) for n in names if n and n.strip()]
    return "(?:" + "|".join(parts) + ")" if parts else None


def apply_config(cfg):
    """Rebuild the few patterns that mention deployment names."""
    global FRUST_BETTER, FRUST_COME, BOT_ADDRESS, MISS, GATE_PATTERNS, FRUST_ACTION
    alias = _alias_alt(cfg["bot_aliases"])
    bot_words = r"you|you're|you\s+are|you\s+guys|y'all|u|bots?" + ("|" + alias[3:-1] if alias else "")
    BOT_ADDRESS = rx(r"\b(?:" + bot_words + r")\b")
    better_who = r"you|you\s+guys|y'all|you\s+all|bots?" + ("|" + alias[3:-1] if alias else "")
    FRUST_BETTER = rx(r"(?:^|[.!?;,:]\s*|\b(?:and|so|now|just|please|then)\s+)(?:please\s+|now\s+|just\s+)?do\s+better\b|\b(?:" + better_who + r")\s+(?:(?:really|all|just)\s+)?(?:need\s+to|needs\s+to|have\s+to|must|should|can|could|better|gotta|to)\s+do\s+better\b|\bnot\s+just\s+[\"']?i(?:'ll|\s+will)\s+do\s+better\b")
    come_after = r"man|guys|dude|really|seriously|you|why|again|that's|this|fix|do" + ("|" + alias[3:-1] if alias else "")
    FRUST_COME = rx(r"(?:^|[.!?;]\s*|[\u2014\u2013]\s*)(?:oh[\s,]+|come\s+on[\s,]+come\s+on[\s,]+)?(?:come\s+on|c'mon|cmon)(?=$|\s*[,.!?;:]|\s+(?:" + come_after + r")\b)")
    report = r"report to the coordinator a miss" + ("|report to " + alias[3:-1] + r" a miss" if alias else "")
    MISS = rx(r"\b(this|that|it)( is| was|'s)? a miss\b|\bis a miss\b|\bflag (it |this |these )?(as )?(a |reported )?miss|\blog (it |this )?as (a )?miss|consider a miss|" + report + r"|huge miss|\bmiss for\b|\bmisses this is the\b")
    hosts = _alias_alt(cfg["install_hosts"])
    inst = r"\binstall\b" + (r"|\bset up\b.{0,20}\b" + hosts + r"\b" if hosts else "")
    GATE_PATTERNS = dict(GATE_PATTERNS)
    GATE_PATTERNS["install"] = rx(inst)
    FRUST_ACTION = ("Treat as a miss: log it in " + cfg["miss_log"] + " with the root cause one step earlier, "
                    "fix it within the gates, and lead the reply with what was fixed; no apology preamble and no options.")


ACTIONS = {
    "friction": "Stop the routine asks or cards; find the cause; route real gates only through the single gate path as one batched decision.",
    "miss_flag": "Log the miss, name the root cause one step earlier, and add or tighten the check that catches a repeat.",
    "shift_left": "Do the free, reversible work and fix the cause one step earlier without asking the owner to choose; if the owner says all bots or bot wide, generalize it.",
    "build_sequence": "Follow the build path: build, challenge, harden, and sandbox-test before anything goes live; gates still apply.",
    "discretion": "Decide within the gates, do it, and tell the owner what was done; no options card.",
    "anomaly_fix": "Check the flagged item against its source of record and correct it within the gates; do not offer options; tell the owner what was fixed.",
    "chase_repeat": "Treat the earlier ask as still open, finish it, and fix why the owner had to repeat or chase it.",
    "delegation_pushback": "Do the step or route it to the owning bot; do not hand it back to the owner.",
    "why_problem": "Find the cause of the problem the owner asked about and fix it within the gates; answer the why in one line.",
    "fact_correction": "the owner's facts override: replace the bot's version with the owner's fact, drop the contradicted assumption, and do not ask the owner to reconfirm.",
    "exploratory": "Answer the question and give one recommendation; change nothing unless the owner also flags a problem.",
    "failure_rescope": "System-level reassessment; no bot miss and no penalty.",
    "outcome_unverified": "Verify the actual outcome before declaring the work done.",
    "approval_ack": "Proceed with the prior proposal within the gates; do not re-ask. 'This is the way' also locks the pattern as the standard.",
    "rejection": "Do not proceed with the prior proposal; apply any alternative the owner states.",
    "directive": "Do the stated task within the gates.",
    "other": "Handle normally under the standing rules.",
}
FIX_CLASSES = {"friction", "miss_flag", "shift_left", "anomaly_fix", "chase_repeat",
               "delegation_pushback", "why_problem", "fact_correction",
               "outcome_unverified"}

def norm(t):
    t = unicodedata.normalize("NFKC", t or "")
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = re.sub(r"\[In reply to [^\]]*\]", " ", t)
    t = re.sub(r"\[Answering your question [^\]]*\]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def rx(p):
    return re.compile(p, re.I)

# Meta statements where the owner defines a signal (quoted examples) are not signals themselves.
NEGATED = rx(r"\b(don't|do not|dont|never|no need to) (shift[- ]left|solve|fix)\b|\bask me first\b")
SARCASM_CARD = rx(r"\b(great|wonderful|lovely|perfect|awesome)\b.{0,25}\b(another|yet another|more)\b.{0,20}\b(card|cards|approval|approvals|step|steps)\b")
BROKEN_AGAIN = rx(r"\b(broken|failed|down|stuck|missing|wrong) again\b|\bagain\b.{0,15}\b(broken|failed)\b")
ASK_WRONG = rx(r"^(what|tell me what)('s| is| was) wrong with\b")
WEIRD_Q = rx(r"^(is|are|was|were|does|do|did)\b.{0,60}\b(weird|strange|odd|wrong)\b.*\?$")
COMMENT = rx(r"^(strange|weird|odd) (times|days|week)\b|^yep\.? weirdos")
WHATABOUT_FIX = rx(r"^(what|how) about\b.{0,80}\b(fix|fixing|correct|correcting|typo|duplicate|missing|broken|error|still|third time|again)\b")
FUTURE_SOLVE = rx(r"\b(will|we'll|we will|going to) solve\b")
META = rx(r"predictive tell|not a \"?what about|my pattern is mechanical|run analysis on my interactions|is code you'd understand")
FRICTION = rx(r"too many (approval |extra |goddamn )?(cards?|steps|approvals|questions)|stop asking|questions you have answers to|why (do|am) i (need to |have to )?(approv|hit|click|open)|why (are|is|did) .{0,30}(cards?|approvals?) (pop|popping|keep)|keep popping up|answered it a dozen|multiple cards|approving the transaction \d")
MISS = rx(r"\b(this|that|it)( is| was|'s)? a miss\b|\bis a miss\b|\bflag (it |this |these )?(as )?(a |reported )?miss|\blog (it |this )?as (a )?miss|consider a miss|report to the coordinator a miss|huge miss|\bmiss for\b|\bmisses this is the\b")
SHIFT = rx(r"shift[- ]left|\bsolve (it|this|that)\b|^source the (error|miss|problem|issue)\b|hunt it down|figure it out\.?$|that's your job|didn't have to tell you")
BUILD = rx(r"build it\. challenge it|challenge it\. harden it|test it in the sand ?box")
DISCRETION = rx(r"as you see fit|resolve it as appropriate|use your (judgment|judgement)|you decide")
DISMISS = rx(r"\boh well\b|\bwhatever\b|\bweirdos\b|nothing wrong|\bi was wrong\b|wrong chat|wrong messages")
ANOMALY = rx(r"\b(weird|strange|odd)\b|looks? off\b|seems? off\b|looked weird|\b(is|are|was|were|looks|seems|sounds) (wrong|incorrect|off)\b|\bwrong\b(?! (chat|messages))|\bincorrect\b|not right\b|doesn't look right|numbers are off|still looks messy|out of whack")
CHASE = rx(r"why am i (still )?(chasing|doing this)|have i been chasing|keep having to ask|asked (the same question )?(twice|2x|again)|you are,? again,? ignoring|repeatedly said|again,? why|still (focusing|missing|stalled|stuck|down|dark)|we're doing this again|crawl around again|need it again to do")
DELEGATE = rx(r"can't you do (that|it)|why (the fuck )?am i doing this and not you|should(?:'ve| have) (delegated|been logged|been a check|been on)|you should have understood|don't make me ask|meat proxy|optioned me to do it|if i have to book it")
WHY = rx(r"\bwhy\b")
WHY_INFO = rx(r"why not\b|why would we not|why i'm a fit|tell me why|explain why|why the pause|that's why|which is why|this is why|why the handoffs|if not why|guess why|you know why|why those flavors")
FACT = rx(r"^(no\b|nope\b|nah\b)|that's not correct|\bnot correct\b|that's not the point|i meant\b|no,? i meant|it's \S+,? not \S+|is wrong,? it's")
NO_ACK = rx(r"^no (problem|worries|need)\b|^no,? that's fine")
EXPLORE = rx(r"^(what|how) about\b|\bshould (we|i)\b|\bcould (we|i)\b|\bwould it\b|\bwhat if\b|\bhow can we\b|\bhow do we\b")
COMPLAINT_TAIL = rx(r"don't want|bad data|still|again|wrong|missing|issue")
ACK = rx(r"^(good|fine|ok|okay|great|perfect|excellent|nice|yes|yep|yeah|approved|correct|agreed|deal|go|go ahead|do it|proceed|sounds good|fair enough|understood|bingo|right|exactly|this is the way|love it|thanks|thank you|good move|good simpler)\b[.!]?$")
ACK_SHORT = rx(r"^(good|fine|ok|okay|great|perfect|excellent|approved|agreed|deal|go ahead|sounds good|fair enough|this is the way)\b")
REJECT = rx(r"^(no|nope|nah)\b[.!]?$")
IMPERATIVE = rx(r"^(please )?(fix|check|do|make|have|tell|send|add|build|run|pull|get|log|flag|update|remove|stop|start|review|ensure|confirm|use|move|put|set|create|write|find|look|go|keep|close|open|print|order|book|call|schedule|draft|prepare|install|delete)\b")

GATE_PATTERNS = {
    "money": rx(r"\b(buy|order|purchase|pay|subscribe|renew|refund|transfer|book|tip)\b|\bmove money\b|\b(send|move|wire) (funds|money)\b|\$\d"),
    "outside_send": rx(r"\b(send|email|reply|forward|submit|post)\b.{0,40}\b(to|him|her|them)\b|\bsend (it|that|them)\b"),
    "install": rx(r"\binstall\b"),
    "deletion": rx(r"\b(delete|remove|wipe|erase|shred|cancel)\b"),
    "rule_change": rx(r"\b(rule|rules|standing rule|standing-rules)\b"),
}
INTERNAL = rx(r"\b(log|flag|record|note|index)\b")

def gates_for(text, cls):
    if cls not in FIX_CLASSES and cls not in ("discretion", "build_sequence", "directive", "approval_ack", "failure_rescope"):
        return []
    hits = []
    for g, p in GATE_PATTERNS.items():
        if p.search(text):
            if g == "deletion" and INTERNAL.search(text) and not rx(r"\b(delete|wipe|erase|shred)\b").search(text):
                continue
            hits.append(g)
    return hits

# Frustration is folded into miss_flag: same log, earlier root cause, and fix.
FUCK = r"(?:f+u+c+k+(?:ing|in['’]?|ed|s)?|f[\*#$%@_.-]{2,}(?:k?ing|ing|in)?|f[-*]u[-*]c[-*]k\w*|frickin(?:g)?|freaking|effing)"
FRUST_SERIOUS = rx(r"\b(?:are\s+(?:you|u|you\s+guys|y'all)\s+(?:being\s+|completely\s+|actually\s+)?" + FUCK + r"?\s*serious|are\s+you\s+(?:" + FUCK + r"\s+)?(?:kidding|joking)(?:\s+me)?|you\s+(?:gotta|got\s+to|have\s+to)\s+be\s+(?:kidding|joking)(?:\s+me)?)\b|\bseriously\s*(?:\?+|[!?][?!]*)|(?:^|[.!?]\s+)seriously\s*(?:!|\.|$)")
FRUST_WITH = rx(r"\b(?:" + FUCK + r"|messing|playing|kidding|joking)\s+(?:around\s+)?with\s+me\b")
FRUST_BETTER = rx(r"(?:^|[.!?;,:]\s*|\b(?:and|so|now|just|please|then)\s+)(?:please\s+|now\s+|just\s+)?do\s+better\b|\b(?:you|you\s+guys|y'all|you\s+all|bots?)\s+(?:(?:really|all|just)\s+)?(?:need\s+to|needs\s+to|have\s+to|must|should|can|could|better|gotta|to)\s+do\s+better\b|\bnot\s+just\s+[\"']?i(?:'ll|\s+will)\s+do\s+better\b")
FRUST_COME = rx(r"(?:^|[.!?;]\s*|[—–]\s*)(?:oh[\s,]+|come\s+on[\s,]+come\s+on[\s,]+)?(?:come\s+on|c'mon|cmon)(?=$|\s*[,.!?;:]|\s+(?:man|guys|dude|really|seriously|you|why|again|that's|this|fix|do)\b)")
POSITIVE_SURPRISE = rx(r"\b(?:that'?s|this\s+is|it'?s|that\s+is|this'?s)\s+(?:so\s+|really\s+|absolutely\s+)?(?:great|amazing|awesome|wonderful|fantastic|incredible|excellent|good\s+news|perfect)\b|\b(?:great|awesome|amazing|fantastic|wonderful)\s+news\b|\b(?:i\s+love\s+(?:it|this|that)|congratulations|congrats|no\s+way,?\s+(?:great|awesome)|yay)\b")
FRUST_COMPLAINT = rx(r"\b(?:do\s+better|another|again|still|broken|wrong|failed|miss|useless|ridiculous)\b")
FRUST_META = rx(r"\b(?:toss\s+in|training\s+data|shows?\s+up\s+(?:more\s+than\s+)?\d+|(?:when|if)\s+i\s+say)\b")
THIRD_PARTY = rx(r"\b(?:my\s+wife|my\s+husband|my\s+mother|my\s+father|my\s+son|my\s+daughter|wife|husband|he|she|they|him|her|them|we|i|i'll|i'm|vendor|contractor|landlord|kids?)\b")
BOT_ADDRESS = rx(r"\b(?:you|you're|you\s+are|you\s+guys|y'all|u|bots?)\b")

def frustration(t):
    # Ignore phrases merely quoted as names or examples of a signal, and messages defining the signal.
    if FRUST_META.search(t) and (FUCK_ANY.search(t) or rx(r"serious|do\s+better|come\s+on|shift\s+left").search(t)):
        return False
    s = re.sub(r"\"[^\"]*\"", lambda m: m.group(0)[1:-1] if m.group(0)[1:-1].strip() == t[1:-1].strip() else " ", t)
    # Restore the owner's rejection of a bot's verbal promise, quoted or not.
    if rx(r"\bnot\s+just\s+[\"']?i(?:'ll|\s+will)\s+do\s+better").search(t):
        return True
    serious = [m for m in FRUST_SERIOUS.finditer(s)
               if not rx(r"(?:if|whether)\s+(?:or\s+not\s+)?$").search(s[:m.start()])]
    serious = [m for m in serious
               if not rx(r"\b(?:if|whether|check|ask|tell\s+me)\s*$").search(s[max(0, m.start()-16):m.start()])]
    positive = bool(POSITIVE_SURPRISE.search(s)) and not FRUST_COMPLAINT.search(s)
    if serious and not positive:
        return True
    for m in FRUST_WITH.finditer(s):
        before = re.split(r"[.!?;,:]", s[:m.start()])[-1].strip()
        third = list(THIRD_PARTY.finditer(before))
        bot = list(BOT_ADDRESS.finditer(before))
        if third and (not bot or third[-1].start() > bot[-1].start()):
            continue
        direct = rx(r"^(?:(?:please|just|now|so|and|but|oh|okay|ok|seriously|also|why|are|were|is|do|don't|not|stop|quit|keep|what's|what)\s*)*$").search(before)
        if (direct or bot) and not positive:
            return True
    if FRUST_BETTER.search(s):
        return True
    if FRUST_COME.search(s) and not positive:
        return True
    return False

FUCK_ANY = rx(FUCK + r"\s+with\s+me")
FRUST_ACTION = "Treat as a miss: log it in the miss log with the root cause one step earlier, fix it within the gates, and lead the reply with what was fixed; no apology preamble and no options."

# Governance and effort signals, folded into existing classes with signal-specific actions.
# Each is checked after meta statements, negations, friction, frustration and explicit misses.
GOV_SIGNALS = [
    ("process_miss", "miss_flag", rx(
        r"\b(?:not\s+(?:using|challeng\w*|backtest\w*|testing|ensuring|checking)|skipping|skipped|bypassing|ignoring)\b[^.?!]{0,260}?"
        r"\b(?:challeng\w*|backtest\w*|checks?|process|standards?|reviews?)\b[^.?!]{0,160}?"
        r"\b(?:lazy|laziness|cutting corners|cut corners|masking|a miss)\b"
        r"|\bescape[ -]hatch(?:es)?\b[^.?!]{0,100}?\b(?:masking|masquerad\w*|cutting corners|cheat\w*|a miss)\b"
        r"|\breviewed-by\s*:\s*[\"']?none\b[^.?!]{0,80}?\b(?:masking|cutting corners|a miss)\b"),
     "Log the miss, complete every skipped required step (correct problem and boundaries, outside challenge, backtest), and close escape hatches that let a bypass look like a review."),
    ("soften", "fact_correction", rx(
        r"\bsoften (?:the |those |these |your |any )?(?:claims|conclusions|statements|language|wording)\b"
        r"|\b(?:i|we) (?:can't|cannot|can not|couldn't|am unable to|are unable to) (?:use|share|include|publish|disclose|provide) "
        r"(?:any |the )?(?:real|actual|specific|identifying|private|exact) (?:numbers|figures|data|stories|examples|names|details)\b"),
     "Apply the owner's constraint: soften unsupported claims, and do not invent numbers, figures, stories or examples."),
    ("boundaries", "fact_correction", rx(
        r"\b(?:define|defining|establish|set|identify|set out)\s+(?:the\s+)?(?:problem(?:'s)?\s+)?(?:boundaries|boundary|scope|edges)\b[^.?!]{0,100}?\b(?:before|first|root causes?|causes?)\b"
        r"|\b(?:can't|cannot|can not|don't|do not|never)\s+(?:find|hunt for|look for|search for)\s+(?:a |the )?root causes?\s+(?:until|without|before)\b"
        r"|\bbefore\s+(?:you\s+)?(?:find\w*|hunt\w*|look\w*|search\w*|fix\w*)\s+(?:for\s+)?(?:the\s+|a\s+)?(?:root )?causes?\b[^.?!]{0,80}?\b(?:boundaries|boundary|scope|edges)\b"
        r"|\b(?:crutch(?:es)?)\b[^.?!]{0,80}\bconstraints?\b|\bconstraints?\b[^.?!]{0,80}\bcrutch(?:es)?\b"
        r"|\bcap\b[^.?!]{0,80}\bprotects?\b[^.?!]{0,100}\b(?:constraint|stays|keep)\b"),
     "Define the problem and its boundaries before looking for a root cause. Keep a cap that protects a real boundary (budget, usage, safety gate); a cap that only hides an unfound cause is a crutch to fix."),
    ("outside", "fact_correction", rx(
        r"\b(?:never|don't|do not|dont|stop)\s+(?:paste|copy|insert|adopt|import|apply)\w*\s+[^.?!]{0,60}?\b(?:outside|external|someone else's|another author's|other people's|perfection)\b[^.?!]{0,40}?\bprompts?\b"
        r"|\b(?:outside|external|other people's|perfection)\s+(?:perfection\s+)?prompts?\b[^.?!]{0,140}?\b(?:never|don't|do not|wholesale|unchanged|context|scoped)\b"
        r"|\bprompt like that\b[^.?!]{0,120}?\b(?:damage|harm)\b"
        r"|\boutside prompt\b[^.?!]{0,100}?\b(?:no budget|unconstrained|no financial constraints)\b"),
     "Treat an outside prompt as scoped to its author's context and constraints. Take only the applicable idea, in our own words; never paste it wholesale into our bots."),
    ("enforced", "build_sequence", rx(
        r"\b(?:ai|bots?|models?|synthetic intelligence|you(?:'re| are)?(?: all)?)\b[^.?!]{0,100}?\b(?:lazy|lazily|shortcuts)\b"
        r"|\b(?:until|unless)\s+(?:the\s+)?(?:boundaries|limits)\s+are\s+(?:(?:firmly|clearly)\s+)?(?:established|defined|set)\s+and\s+enforced\b"),
     "Do not rely on written intent alone: define the problem's boundaries first and enforce them with checks, because AI takes the shortest path as humans do, only faster."),
    ("root", "why_problem", rx(
        r"\bthere (?:has to|must|should|needs to) be (?:a|some) way to (?:correct|fix|prevent|stop|solve|repair|resolve)\b"
        r"|\bthere (?:has to|must) be (?:a|some) (?:real |permanent )?fix\b"),
     "Find the root cause within the problem's boundaries and fix it permanently within the gates; do not settle for a restart, patch or workaround. Verify that the fix holds."),
    ("simplify", "discretion", rx(
        r"\bsimplify\s+(?:(?:what|whatever|anything|everything|wherever|all)\b[^.?!]{0,30}?\b(?:simplif\w*|can|possible)\b|wherever (?:you can|possible)"
        r"|anything possible|everything possible)"),
     "Simplify what can be simplified without losing meaning or required checks; keep existing gates (money, outside sends, installs, deletions, rule changes) and tell the owner what changed."),
    ("process", "build_sequence", rx(
        r"\b(?:challeng\w*|backtest\w*)\b[^\n]{0,160}?\b(?:those|these|the) (?:steps|checks) are (?:mandatory|required)\b|"
        r"\b(?:follow|run|use|complete)\s+(?:the\s+|our\s+)?(?:standard|usual|required|mandatory)\s+(?:challenge|review|build|testing|backtest\w*)\b"
        r"|\bfollow\s+(?:the\s+|our\s+)?(?:process|standards)\b[^.?!]{0,60}?\b(?:challenge|backtest\w*)\b"
        r"|\b(?:challenge|backtest\w*|backtests?)\b[^.?!]{0,100}?\b(?:mandatory|required)\b"
        r"|\b(?:don't|do not|dont|never|no)\s+(?:skip\w*\s+(?:the\s+|any\s+)?(?:challeng\w*|backtest\w*|checks?|process|steps?)|cut\w*\s+corners)\b"),
     "Follow every required process step: confirm the problem and its boundaries, challenge the work with outside models, and backtest quality and fidelity. No escape hatch counts as completing a step."),
    ("faster", "shift_left", rx(
        r"^(?:please\s+|just\s+|now\s+|ok(?:ay)?[,.]?\s+)?(?:go|work|move|run|be)\s+faster\b"
        r"|\b(?:go|going|work|working|move|moving)\s+fast(?:\s*er)?\b[^.?!]{0,80}?\b(?:ignore|ignoring|skip|skipping|sacrific\w*|drop\w*|bypass\w*)\b[^.?!]{0,40}?\b(?:standards?|process(?:es)?|checks?|steps?|quality)\b"
        r"|\b(?:faster|quicker|speed up|be faster)\b[^.?!]{0,60}?\bwithout\s+(?:sacrificing|skipping|ignoring|dropping|weakening|bypassing)\s+(?:our\s+|the\s+|any\s+)?(?:process|standards?|checks?|steps?|quality)\b"
        r"|\b(?:go|going)\s+fast\s*er\b[^.?!]{0,40}?\b(?:mean|means)\b[^.?!]{0,40}?\bignore\b"),
     "Shift left: find ways to go faster by catching problems earlier, simplifying, and automating checks. Keep every required process step and standard; speed never justifies skipping a challenge or backtest."),
    ("effort", "build_sequence", rx(
        r"\bproportional(?:ly)?\s+(?:requirements|effort|to)\b[^.?!]{0,80}"
        r"|\b(?:route|assign|set|match|choose|use)\b[^.?!]{0,60}?\beffort\b[^.?!]{0,60}?\b(?:proportion\w*|need\w*|task|tasks|complexity|requirements)\b"
        r"|\b(?:route|assign|match)\b[^.?!]{0,60}?\b(?:low|medium|high|max|maximum)\s+effort\b"
        r"|\b(?:proportional|proportionate)\s+effort\b"
        r"|\brun\s+(?:at\s+)?medium\b[^.?!]{0,100}?\b(?:challeng\w*)\b[^.?!]{0,120}?\b(?:max|maximum)\b"),
     "Future-state design: record the effort each task needs. Route work and set effort in proportion to the need; start at medium, have two adversarial models challenge it, and use maximum effort only for the fixes and edge cases. Do not dispute every finding."),
]
GOV_NEG = rx(r"\b(?:don't|do not|dont|never|no need to|not asking you to)\s+(?:just\s+)?$")
GOV_QUESTION = rx(r"^(?:(?:what|how) about\b|what if\b|(?:should|could|would|can|do|does|did|is|are|will)\s+(?:we|i|you|it|they)\b)")
GOV_META = rx(r"\bwhen i say\b|\btraining data\b|\bthe phrase\b")
GOV_ATTRIBUTED = rx(
    r"\b(?:said|says|wrote|writes|told me|quoted)\s*[:,]?\s*(?:\"[^\"]*\"|'(?:[^']|(?<=\w)'(?=\w))*')"
    r"|\b(?:vendor|contractor|client|customer|author|reviewer|he|she|they)\s+(?:said|says|wrote)\b[^.!]*")

def governance(t):
    """Return (class, why, action) for governance signals, combining every signal in a compound message."""
    if GOV_META.search(t) or GOV_QUESTION.search(t) or EXPLORE.search(t):
        return None
    s = GOV_ATTRIBUTED.sub(" ", t)
    found = []
    negated = False
    for key, cls, pattern, action in GOV_SIGNALS:
        for m in pattern.finditer(s):
            if key == "enforced":
                # A remark about laziness counts only when tied to enforced boundaries.
                start = max([s.rfind(ch, 0, m.start()) for ch in ".!?;"] + [-1]) + 1
                ends = [i for i in (s.find(ch, m.end()) for ch in ".!?;") if i != -1]
                sentence = s[start:min(ends) if ends else len(s)]
                if not rx(r"\b(?:boundaries|boundary|enforced|enforcement|guardrails)\b").search(sentence):
                    continue
            if GOV_NEG.search(s[:m.start()]):
                # Skip this negated occurrence; another signal in the same message still applies.
                negated = True
                continue
            found.append((m.start(), key, cls, action))
            break
    if not found:
        if negated:
            return ("directive", "the owner says not to apply the fix signal; follow the stated instruction", ACTIONS["directive"])
        return None
    found.sort(key=lambda x: x[0])
    primary = next((f for f in found if f[1] == "process_miss"), found[0])
    cls = primary[2]
    actions = [primary[3]] + [f[3] for f in found if f is not primary]
    # Keep an explicit delegation in the same message: the owner still wants the delegated task done.
    if DISCRETION.search(s) and primary[1] != "process_miss":
        cls = "discretion"
        actions = [ACTIONS["discretion"]] + actions
    return cls, "governance signal: " + ", ".join(f[1] for f in found), " ".join(dict.fromkeys(actions))

# System-level reassessment and unverified outcomes (0.3.0).
RESCOPE_ACTION = (
    "System-level flag, not a bot miss: do not log a miss or apply a penalty. Pause further attempts; do not simply stop and escalate. "
    "Query past interactions for this problem, restate the problem in your own words (not copied from the ticket), "
    "state its boundary and cause evidence, decide whether it is the right problem with the wrong solution or the wrong problem, "
    "and name what the failures ruled out. Then choose the next attempt within the gates.")
OUTCOME_ACTION = (
    "Treat the work as incomplete: check the actual outcome against the source of record, attach that evidence, "
    "and finish whatever is missing within the gates. Do not declare it done without proof.")
SKIPPED_RESCOPE_ACTION = (
    "Log the miss for skipping a due reassessment: complete the reassessment now, restating the problem in your own words "
    "from past interactions, with the verdict and what the failures ruled out, before any further attempt.")

_N = r"(?:[3-9]|[1-9]\d+|three|third|four|fourth|five|fifth|several|repeated)"
SKIPPED_RESCOPE = rx(
    r"\b(?:skip\w*|bypass\w*|ignored|didn't|did not|never)\s+(?:do\s+|doing\s+|perform\w*\s+)?(?:the\s+|a\s+|any\s+)?(?:required\s+|due\s+)?"
    r"(?:re-?scop\w*|re-?evaluat\w*|re-?assess\w*)\b"
    r"|\bno\s+(?:re-?scop\w*|re-?evaluat\w*|re-?assess\w*)\b[^.?!]{0,80}\b(?:happened|was done|occurred)\b")
RESCOPE = rx(
    r"\bafter\s+(?:the\s+)?" + _N + r"\s+(?:failed\s+|unsuccessful\s+)?(?:tries|try|attempts?|failures?|failed tries|times)\b"
    r"|\b(?:tried|attempted|failed)\b[^.?!]{0,60}?\b" + _N + r"\s+(?:times|attempts|tries)\b"
    r"|\b(?:wrong|incorrect) solution to the right problem\b|\bright problem\b[^.?!]{0,40}\bwrong solution\b"
    r"|\b(?:restate|rewrite|rephrase|explain|describe|define|put)\s+(?:the\s+|this\s+|that\s+)?(?:problem|issue)\s+(?:in(?:to)?\s+)?(?:your|our)\s+own\s+(?:words|wording)\b"
    r"|\b(?:restate|rewrite|rephrase|explain|describe|defining|restating)\s+(?:the\s+|this\s+|that\s+)?(?:problem|issue)\s+yourself\b"
    r"|\brestat(?:e|ing|ement)\s+(?:of\s+)?(?:the\s+|a\s+|this\s+)?(?:problem|issue)\b"
    r"|\b(?:re-?scope|re-?evaluat\w*|re-?assess\w*)\b[^.?!]{0,60}\b(?:is not|isn't|not)\s+(?:a\s+)?(?:bot\s+)?(?:miss|failure)\b"
    r"|\bwhat\s+(?:the|those|these)\s+(?:failures|attempts|tries)\s+ruled out\b"
    r"|\b(?:reconsider|reassess|re-evaluate|reevaluate)\b[^.?!]{0,60}\b(?:solving|addressing)\s+the\s+(?:right|wrong)\s+problem\b")
OUTCOME = rx(
    r"\b(?:90|ninety)\s*(?:%|percent)\s+(?:of\s+)?(?:an?\s+|the\s+)?(?:answer|solution|result|job)\b"
    r"|\b(?:declared?|declaring|marked?|marking|called?|calling|said|told me|reported?|closed?|closing)\b[^.?!]{0,70}?"
    r"\b(?:done|complete|completed|finished|fixed|solved|closed|resolved)\b[^.?!]{0,80}?"
    r"\b(?:without|before)\s+(?:(?:any|the|its|actual)\s+)*(?:proof|verif\w*|check\w*|confirm\w*|evidence|prov\w*)\b"
    r"|\b(?:don't|do not|dont|never)\s+(?:mark|declare|call|report)\w*\b[^.?!]{0,60}?\b(?:done|complete|completed|finished)\b"
    r"[^.?!]{0,40}?\b(?:until|unless|before|without)\b[^.?!]{0,60}?\b(?:proof|outcome|result|verif\w*|eviden\w*|prov\w*)\b"
    r"|\b(?:verify|check|confirm|prove)\s+(?:the\s+|your\s+|its\s+)?(?:actual\s+)?(?:outcome|result)s?\s+before\s+(?:you\s+)?"
    r"(?:call\w*|mark\w*|declar\w*|clos\w*|report\w*|say\w*)\b"
    r"|\b(?:closed|completed|finished|submitted)\b[^.?!]{0,40}[,;.]?\s*(?:but\s+)?where(?:'s|\s+is)\s+(?:the\s+)?(?:evidence|proof)\b"
    r"|\b(?:skipped|skipping|missing|omitted)\s+(?:the\s+)?(?:outcome|result)\s+(?:check|verification)\b"
    r"|\b(?:outcome|result)s?\s+(?:(?:was|were|is|are|has been|have been)\s+)?(?:unverified|not verified|never verified|not checked|never checked)\b"
    r"|\b(?:never|didn't|did not|haven't|have not)\s+(?:checked|verified|confirmed)\s+(?:the\s+|that\s+the\s+)?(?:outcome|result)s?\b")

def rescope_signals(t):
    """Owner messages about reassessing a problem or proving an outcome."""
    if GOV_META.search(t) or GOV_QUESTION.search(t) or EXPLORE.search(t):
        return None
    q = GOV_ATTRIBUTED.sub(" ", t)
    skip = SKIPPED_RESCOPE.search(q)
    res = RESCOPE.search(q)
    out = OUTCOME.search(q)
    # A numeric retry rule alone is not this signal unless it asks for reassessment.
    if res and not rx(r"\b(?:problem|issue|re-?evaluat\w*|re-?assess\w*|re-?scop\w*|reconsider\w*|restat\w*|rethink|understand\w*|step back|wrong|ruled out|own words)\b").search(q):
        res = None
    if skip:
        prefix = q[:skip.start()]
        if rx(r"\b(?:don't|do not|dont|never|no need to)\s+$").search(prefix):
            return ("build_sequence", "the owner requires a due reassessment", SKIPPED_RESCOPE_ACTION.replace(
                "Log the miss for skipping a due reassessment: complete", "Do not skip a due reassessment: complete"))
        # "never reassessed" etc. are skipped checks; require context about repeated failures.
        if rx(r"\b(?:re-?scop\w*|re-?assess\w*|re-?evaluat\w*)\b|" + _N + r"\s+(?:failed\s+)?(?:tries|attempts|failures)").search(q):
            return ("miss_flag", "skipped a due reassessment", SKIPPED_RESCOPE_ACTION)
    if skip and not res and not out:
        return None
    if res and GOV_NEG.search(q[:res.start()]):
        return ("directive", "the owner says not to apply the fix signal; follow the stated instruction", ACTIONS["directive"])
    found = []
    if res:
        found.append((res.start(), "failure_rescope", RESCOPE_ACTION))
    if out:
        found.append((out.start(), "outcome_unverified", OUTCOME_ACTION))
    if not found:
        return None
    found.sort(key=lambda x: x[0])
    return found[0][1], "reassessment signal: " + ", ".join(f[1] for f in found), " ".join(f[2] for f in found)

# The owner saying that a reassessment itself is not a miss must not be read as a miss flag.
NOT_A_RESCOPE_MISS = rx(
    r"\b(?:re-?scop\w*|restat\w*|re-?evaluat\w*|re-?assess\w*)\b[^.?!]{0,80}?\b(?:is not|isn't|not)\s+(?:a\s+)?(?:bot\s+)?(?:miss|failure)\b"
    r"|\b(?:don't|do not|dont|never)\s+(?:log|flag|mark|record|consider|grade)\w*\s+(?:it|this|that|a rescope|the rescope|the restatement)\s+(?:as\s+)?(?:a\s+)?(?:miss|failure)\b")

def classify(message, prev=None):
    t = norm(message)
    gov_action = None
    low = t.lower()
    cls, why = "other", "no signal pattern"
    question = t.endswith("?")
    if META.search(t) or (FRUST_META.search(t) and (FUCK_ANY.search(t) or rx(r"are you serious|do\s+better").search(t))):
        cls, why = "other", "meta statement about signals, not a signal"
    elif NEGATED.search(t):
        cls, why = "directive", "the owner says not to apply the fix signal; follow the stated instruction"
    elif FRICTION.search(t) or SARCASM_CARD.search(t):
        cls, why = "friction", "too many cards/steps/questions"
    elif frustration(t):
        cls, why = "miss_flag", "frustration treated as a miss"
    elif NOT_A_RESCOPE_MISS.search(t) and (rescope := rescope_signals(t)) and rescope[0] in ("failure_rescope", "outcome_unverified"):
        cls, why, gov_action = rescope
        remaining = NOT_A_RESCOPE_MISS.sub(" ", t)
        if MISS.search(remaining):
            cls, why = "miss_flag", "miss flag"
            gov_action = ACTIONS["miss_flag"] + " " + gov_action
    elif MISS.search(t):
        cls, why = "miss_flag", "miss flag"
    elif (rescope := rescope_signals(t)):
        cls, why, gov_action = rescope
    elif (gov := governance(t)):
        cls, why, gov_action = gov
    elif SHIFT.search(t) and not FUTURE_SOLVE.search(t):
        cls, why = "shift_left", "shift left / solve it / source the error"
    elif BUILD.search(t):
        cls, why = "build_sequence", "build, challenge, harden, sandbox"
    elif DISCRETION.search(t):
        cls, why = "discretion", "discretion granted"
    elif ASK_WRONG.search(t) or COMMENT.search(t):
        cls, why = ("directive", "asks for an assessment") if ASK_WRONG.search(t) else ("other", "conversational comment")
    elif WEIRD_Q.search(t):
        cls, why = "exploratory", "asks whether something is off"
    elif WHATABOUT_FIX.search(t):
        cls, why = "anomaly_fix", "what-about phrased as a complaint or fix request"
    elif ANOMALY.search(t) and not DISMISS.search(t) and not rx(r"^(what|how) about\b").search(t):
        cls, why = "anomaly_fix", "anomaly or wrongness statement"
    elif CHASE.search(t) or BROKEN_AGAIN.search(t):
        cls, why = "chase_repeat", "repeat or chase"
    elif DELEGATE.search(t):
        cls, why = "delegation_pushback", "work handed back to the owner"
    elif WHY.search(t) and not WHY_INFO.search(t):
        cls, why = "why_problem", "why-question about a problem"
    elif rx(r"^(could|can|should|would) (we|you)\b|^what about\b").search(t) and rx(r"\b(fix|fixing|correct|repair|broken|typo)\b").search(t) and not NEGATED.search(t):
        cls, why = "anomaly_fix", "question that asks for a fix"
    elif rx(r"^(what|how) about\b").search(t) and COMPLAINT_TAIL.search(t):
        cls, why = "anomaly_fix", "what-about phrased as a complaint"
    elif EXPLORE.search(t):
        cls, why = "exploratory", "exploratory question"
    elif NO_ACK.search(t):
        cls, why = "approval_ack", "no problem / fine"
    elif REJECT.search(t):
        cls, why = "rejection", "bare no"
    elif FACT.search(t):
        cls, why = "fact_correction", "correction"
    elif ACK.search(t) or (ACK_SHORT.search(t) and len(t) <= 40 and not question):
        cls, why = "approval_ack", "short acknowledgement"
    elif IMPERATIVE.search(t) and not question or (DISMISS.search(t) and rx(r"\b(move|put|send|check|fix|add|log)\b").search(t)):
        cls, why = "directive", "imperative"
    gates = gates_for(t, cls)
    fix = cls in FIX_CLASSES
    return {
        "class": cls,
        "action": gov_action if gov_action is not None else FRUST_ACTION if why == "frustration treated as a miss" else ACTIONS[cls],
        "fix_intent": fix,
        "offer_options": False if fix or cls in ("discretion", "build_sequence", "failure_rescope") else None,
        "gated": bool(gates),
        "gates": gates,
        "route": CONFIG["gate_rule"] if gates else "owner bot",
        "why": why,
    }

def selftest(path, split=None, verbose=True):
    data = json.loads(Path(path).read_text())
    rows = [c for c in data["cases"] if not split or c["split"] == split]
    fails = []
    by = {}
    for c in rows:
        got = classify(c["text"], c.get("prev"))
        ok = got["class"] == c["expect"]
        if ok and "gated" in c:
            ok = got["gated"] == c["gated"]
        s = by.setdefault(c["split"], [0, 0])
        s[1] += 1
        if ok:
            s[0] += 1
        else:
            fails.append((c["id"], c["expect"], got["class"], got["gated"], c["text"][:90]))
    if verbose:
        for k, (a, b) in sorted(by.items()):
            print("%s: %d/%d" % (k, a, b))
        for f in fails:
            print("FAIL", f)
    return len(rows) - len(fails), len(rows), fails

CONFIG = load_config()
apply_config(CONFIG)


def main():
    global CONFIG
    ap = argparse.ArgumentParser(description="Classify an owner's message into an intent signal class.")
    ap.add_argument("cmd", nargs="?", choices=["classify", "selftest"])
    ap.add_argument("message", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cases", default=str(CASES))
    ap.add_argument("--split")
    ap.add_argument("--config", default=None)
    a = ap.parse_args()
    if a.config:
        CONFIG = load_config(a.config)
        apply_config(CONFIG)
    if a.cmd == "selftest":
        ok, n, fails = selftest(a.cases, a.split)
        if a.split:
            return 0 if not fails else 1
        # Regression and red-team cases must all pass; held-out must reach the 80% review floor.
        data = json.loads(Path(a.cases).read_text())["cases"]
        reassessment_bad = False
        if Path(a.cases).resolve() == CASES.resolve():
            sys.path.insert(0, str(HERE))
            import history_context
            reassessment_bad = bool(history_context.selftest()[2])
        held = [c for c in data if c["split"] == "heldout"]
        held_bad = sum(1 for f in fails if f[0].startswith("H"))
        hard_fail = any(not f[0].startswith("H") for f in fails)
        held_ok = not held or (len(held) - held_bad) / len(held) >= 0.80
        return 0 if not hard_fail and held_ok and not reassessment_bad else 1
    if a.cmd == "classify":
        msg = a.message if a.message is not None else sys.stdin.read()
        res = classify(msg)
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            print("%s | %s%s" % (res["class"], res["action"], " | gated: " + ",".join(res["gates"]) + " -> " + CONFIG["gate_rule"] if res["gated"] else ""))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
