"""Deterministic synthetic intake state machine; not clinical decision support."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re

QUESTIONS=[
    ("complaint","What is the main concern in this fictional case?"),
    ("onset","When did the concern begin?"),
    ("description","How would the fictional patient describe the concern?"),
    ("associated","What other symptoms, if any, are explicitly reported?"),
    ("history","What relevant history, medications or allergies are explicitly reported?"),
]
NOTICE="This fictional example is not medical advice, diagnosis or an emergency monitoring service."
URGENT="The demo cannot assess emergencies. If this describes a real emergency, stop and contact local emergency services or seek urgent medical care. No clinician has been notified."

@dataclass
class Interview:
    answers: dict = field(default_factory=dict)
    status: str = "active"
    created: datetime = field(default_factory=lambda:datetime.now(timezone.utc))

    def question(self):
        if self.status!="active": return ""
        return QUESTIONS[len(self.answers)][1]

    def submit(self,text):
        if self.status!="active": raise ValueError("Interview ended")
        text=text.strip()
        if not 1<=len(text)<=1000: raise ValueError("Answer must contain 1–1000 characters")
        key=QUESTIONS[len(self.answers)][0]
        self.answers[key]=text
        if len(self.answers)==len(QUESTIONS): self.status="completed"
        return self.question()

    def stop_for_help(self):
        if self.status=="active": self.status="stopped"
        return URGENT

    def brief(self):
        if self.status=="active": raise ValueError("Interview not finished")
        return {"status":self.status,"chief_concern":self.answers.get("complaint","Not reported"),
                "onset":self.answers.get("onset","Not reported"),
                "description":self.answers.get("description","Not reported"),
                "associated_symptoms":self.answers.get("associated","Not reported"),
                "reported_history":self.answers.get("history","Not reported"),
                "review_note":"Unasked or unanswered findings are not assessed. No diagnosis or clinical clearance.",
                "notice":NOTICE}
