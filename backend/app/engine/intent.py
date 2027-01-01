"""Conservative English intent patterns. Keep source strings and offsets intact."""
import re

PENDING = re.compile(
    r"\b(?:not(?:\s+yet)?|(?:has|have|had|is|are|was|were|do|does|did|can|could|would)n['’]?t"
    r"(?:\s+yet)?|never)\s+(?:been\s+)?(?:decid\w*|approv\w*|confirm\w*|agreed?|"
    r"finali[sz]\w*|sure|settled|know|clear|signed off|committed|authori[sz]\w*)\b"
    r"|\b(?:unapproved|undecided|unconfirmed|unsettled|unresolved|unsure|provisional|"
    r"pending|awaiting|subject to approval|not final|not set|not certain|not ready to commit|"
    r"still deciding|still discussing|yet to (?:approve|confirm|decide)|up for discussion)\b", re.I
)
WISH = re.compile(
    r"\b(?:would (?:be|like|love)|(?:we|i)['’]d (?:like|love)|nice[- ]to[- ]have|"
    r"someday|eventually|later on|in (?:the )?future|in phase (?:two|2)|"
    r"consider(?:ing)?|thinking (?:about|of)|possibly|may (?:need|want|add|include)|"
    r"wish list|if possible|depending on|whether|not sure|not decided)\b", re.I
)
REFERENCE = re.compile(
    r"\b(?:(?:reference|example|inspiration|competitor(?:['’]s)?|old|previous|existing|current|other)"
    r"\s+(?:web\s*)?(?:site|app|design|page|store|platform|project|version)|"
    r"(?:for|as (?:a|an)) (?:reference|inspiration|example)|"
    r"(?:their|another) (?:website|site)|(?:inspired by|just like|similar to)|"
    r"(?:our|the) competitor(?:s)? (?:has|have|uses?|offers?))\b", re.I
)
ACCEPTANCE = re.compile(
    r"\b(?:definition of done|acceptance criteria|sign[- ]off criteria|"
    r"(?:is|are|considered|will be) (?:done|complete|finished|accepted|ready) (?:when|once|if)|"
    r"must (?:load|work|run|pass|support|render|respond) (?:on|in|within|under|across|all|both|at)|"
    r"(?:page|site|website) (?:should|must) load)\b", re.I
)
PAGE_SCOPE = re.compile(
    r"\b(?:(?:single|one|two|three|four|five|six|seven|eight|nine|ten|twelve|\d{1,3})"
    r"[- ]pages?(?: (?:web\s*site|site))?|landing page|one[- ]pager|"
    r"(?:home|contact|services|pricing|about|portfolio|gallery|menu) page)\b", re.I
)
BUSINESS = re.compile(
    r"\b(?:web\s*site|site|landing page|one[- ]pager) for (?:my|our|the|a|an) "
    r"(?:[\w-]+ ){0,3}(?:clinic|caf[eé]|restaurant|bakery|shop|store|gym|business|"
    r"studio|agency|practice|salon|hotel|school|nonprofit|portfolio|event|company)\b", re.I
)
ASSET_OWNER = re.compile(
    r"\b(?:we|i|they|(?:our|my|the) [\w-]+(?: [\w-]+)?|[A-Za-z]+)"
    r"(?:['’]ll| will| shall| will be responsible for) (?:supply|provide|send|write|prepare|share|deliver|create)"
    r"\b.{0,60}\b(?:text|copy|content|photos?|logos?|images?|assets?|videos?)\b", re.I
)
RELATIVE_DATE = re.compile(
    r"\b(?:before|by|after|around|in time for|ahead of|prior to)\s+(?:the )?"
    r"(?:diwali|holi|eid|christmas|dussehra|new year|independence day|"
    r"next (?:week|month|quarter)|(?:this )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"(?:end|start) of (?:the )?(?:week|month|year|quarter))\b|\b(?:tomorrow|next week|next month)\b", re.I
)
BOUND = re.compile(
    r"\b(?:no more than|not more than|not exceeding|no less than|at most|at least|"
    r"less than|more than|up to|below|under|above|over|maximum|minimum|ceiling|cap|limit|"
    r"must not exceed|cannot exceed|should not exceed|not exceed|within)\b|(?:<=|>=|<|>|≤|≥)(?=\s*[$₹€£\d])", re.I
)
SHORT_YES = re.compile(r"yes[,\s]+(?:please\s+)?(?:include|add|enable|build|keep)\s+(?:it|that)(?: please)?", re.I)
DIRECT_QUESTION = re.compile(
    r"(?:can|could|should|would|will) (?:you|we) (?:please )?(?:include|add|enable|build|keep) "
    r"(?:a |an |the )?(.+?)\?", re.I
)


def answer_target(records, sources, index, text):
    """Resolve only an explicit inclusion response to a single, adjacent, literal question."""
    if not index or not SHORT_YES.fullmatch(text):
        return None
    prior = sources[index - 1][2].strip()
    if not prior.endswith("?") or prior.count("?") != 1:
        return None
    candidates = [r for r in records if r.source_index == index - 1 and r.status == "unclear"
                  and DIRECT_QUESTION.fullmatch(r.quote or "")]
    if len(candidates) != 1:
        return None
    row = candidates[0]
    match = DIRECT_QUESTION.fullmatch(row.quote or "")
    if (match and row.field_id == "features" and row.value and "," not in row.value
            and match[1].casefold() == row.value.casefold() and not row.has_negation):
        return row
    return None


def contextual_parent(row, records):
    """A short acceptance needs the previous question to establish its meaning."""
    if row.field_id != "features" or row.status != "confirmed" or not SHORT_YES.fullmatch(row.quote or ""):
        return None
    return next((r for r in records if r.field_id == "features" and r.status == "unclear"
                 and r.source_index == row.source_index - 1 and r.value == row.value
                 and DIRECT_QUESTION.fullmatch(r.quote or "")), None)
