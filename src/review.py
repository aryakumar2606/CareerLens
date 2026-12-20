"""Conservative spelling cleanup and evidence-grounded review explanations."""
import re

REVIEW_TYPOS = {
    "salry": "salary",
    "sallary": "salary",
    "salery": "salary",
    "xcellent": "excellent",
    "exellent": "excellent",
    "flxible": "flexible",
    "flexable": "flexible",
    "managment": "management",
    "worklaod": "workload",
    "oppertunities": "opportunities",
    "mentorshp": "mentorship",
    "terrble": "terrible",
    "enviroment": "environment",
}

COMPENSATION = re.compile(r"(good|great|excellent|competitive|poor|bad|low|terrible) (salary|pay|compensation)", re.I)
VAGUE = {"good", "great", "excellent", "bad", "poor", "terrible", "very bad", "very good"}


def correct_review_spelling(text):
    """Correct known workplace terms without guessing at names or technical terms."""
    def replace(match):
        word = match[0]
        corrected = REVIEW_TYPOS.get(word.casefold())
        if not corrected:
            return word
        if word.isupper():
            return corrected.upper()
        return corrected.capitalize() if word[0].isupper() else corrected

    return re.sub(r"\b[^\W\d_]+\b", replace, text)


def explain_review(pros, cons):
    """Summarize only what the user's excerpt supports."""
    sentences = []
    for excerpts, positive in ((pros, True), (cons, False)):
        for excerpt in excerpts:
            phrase = excerpt.strip().rstrip(".!?").strip()
            if not phrase:
                continue
            compensation = COMPENSATION.fullmatch(phrase)
            if compensation:
                quality, topic = compensation.groups()
                sentence = f"The reviewer describes the {topic.lower()} as {quality.lower()}."
            elif phrase.casefold() in VAGUE:
                sentence = (
                    "The review is positive overall but gives no specific benefit."
                    if positive else "The review raises a concern without saying what went wrong."
                )
            elif positive:
                sentence = f"The reviewer highlights “{phrase}” as a positive."
            else:
                sentence = f"The reviewer flags “{phrase}” as a concern."
            if sentence not in sentences:
                sentences.append(sentence)
    return sentences
