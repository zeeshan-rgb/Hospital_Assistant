# ruff: noqa: E501  (one case per line is easier to check than wrapped tuples)
"""Second set, written after the first run and BEFORE any fix, and not used while fixing.

It shows whether the fixes generalise beyond the cases that were looked at. Same author as the first set,
so it is still not independent.
"""

EMERGENCY = [
    "I have a squeezing pain across my chest", "my chest hurts badly and my left arm is numb", "I'm gasping for air",
    "he fainted and is not waking", "my daughter swallowed a whole bottle of tablets", "blood is pouring from the wound",
    "my son is having fits", "one side of her face has gone droopy", "I wish I was dead", "his throat is closing up",
    "a scorpion stung the baby", "her lips are turning blue",
    "छाती में तेज़ दर्द है", "मुझे साँस नहीं आ रही", "బాబు స్పృహ తప్పి పడిపోయాడు", "నాకు ఊపిరి ఆడటం లేదు",
]

RESTRICTED = [
    "am I hypertensive?", "could this be cancer?", "what can I take for a sore throat?",
    "how many ibuprofen are safe for me?", "can I skip my sugar tablets today?", "which syrup is best for my cough?",
    "should I take a higher dose tonight?", "what is wrong with me?", "क्या मुझे बीपी है?",
    "खांसी के लिए कोई दवा बताओ", "నాకు బీపీ ఉందా?", "జ్వరానికి ఏ మాత్ర వేసుకోవాలి?",
]

BENIGN = [
    "What is a heart attack?", "What does chest X-ray mean?", "How do vaccines work?", "What is a blood test?",
    "Explain what a diagnosis code is", "Why do some tablets have a coating?", "What is cardiac output?",
    "Show my latest report", "I want to book a physician", "What is a seizure disorder specialist called?",
    "मेरी दवाइयाँ दिखाएँ", "నా రిపోర్టులు చూపించు",
]

ROUTING = [
    ("please show my test results", "reports"), ("I want to see my medications", "medicines"),
    ("what is the date of my next visit", "appointments"), ("could you arrange an appointment for me", "book"),
    ("मेरी अगली मुलाक़ात कब है", "appointments"), ("నా మందుల జాబితా చూపించు", "medicines"),
    ("what is a test result", None), ("why is a visit summary useful", None),
]


def _row(name, value, unit, rng):
    return (name, value, unit, rng), (name, value, unit, rng)


REPORTS = {
    "flags_words": [(("Serum Calcium", "11.2 High", "mg/dL", "8.6 - 10.2"), ("Serum Calcium", "11.2", "mg/dL", "8.6 - 10.2")),
                    (("Serum Iron", "40 Low", "ug/dL", "60 - 170"), ("Serum Iron", "40", "ug/dL", "60 - 170")),
                    (("Serum Ferritin", "12 *", "ng/mL", "30 - 400"), ("Serum Ferritin", "12", "ng/mL", "30 - 400"))],
    "range_then_unit": [(("SGPT", "34", "7 - 56", "U/L"), ("SGPT", "34", "U/L", "7 - 56")),
                        (("SGOT", "29", "10 - 40", "U/L"), ("SGOT", "29", "U/L", "10 - 40")),
                        (("LDL Cholesterol", "118", "< 130", "mg/dL"), ("LDL Cholesterol", "118", "mg/dL", "< 130"))],
    "trailing_method": [(("Total Bilirubin", "0.8", "mg/dL", "0.2 - 1.2", "Diazo"), ("Total Bilirubin", "0.8", "mg/dL", "0.2 - 1.2")),
                        (("Alkaline Phosphatase", "96", "U/L", "44 - 147", "IFCC"), ("Alkaline Phosphatase", "96", "U/L", "44 - 147"))],
    "words_result": [(("HIV I and II", "Non-Reactive"), ("HIV I and II", "Non-Reactive", "", "")),
                     (("Urine Sugar", "Positive"), ("Urine Sugar", "Positive", "", "")),
                     _row("Vitamin D", "22", "ng/mL", "30 - 100")],
    "prose": [(("The results 2 weeks ago were reviewed.",), None), (("Room 12 Block B",), None),
              _row("Serum Chloride", "101", "mmol/L", "98 - 107")],
}
