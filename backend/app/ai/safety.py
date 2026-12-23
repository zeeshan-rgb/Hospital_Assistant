"""Deterministic rules that run before any model. They are NOT clinician-reviewed."""
import re

EMERGENCY_PATTERNS = [
    r"chest (pain|pressure|tightness)", r"(can'?t|cannot|unable to|difficulty|trouble|struggling to) breath",
    r"short(ness)? of breath", r"unconscious|passed out|not responding|unresponsive", r"\bstroke\b(?! volume)|face.{0,15}droop|slurred speech",
    r"(severe|heavy|uncontrolled|won'?t stop) bleeding|bleeding (heavily|a lot|won'?t stop)", r"seizure|convulsion",
    r"suicid|kill (myself|himself|herself)|end my life|self[- ]harm", r"overdose|poison|swallowed (bleach|acid)",
    r"(throat|tongue|face).{0,20}swell|anaphyla", r"snake ?bite",
    r"(pain|pressure|tightness)\b.{0,15}\b(in|across|on) (my |his |her |the )?chest",
    r"\bchest\b.{0,20}\b(tight|heavy|hurts?|hurting|crushing)\b",
    r"\b(collapsed|fainted|blacked out)\b|(won'?t|will not|not) wak(e|ing)",
    r"(took|taken|swallowed|ate)\b.{0,15}\b(too many|a (whole )?(bottle|strip|packet) of)\b.{0,20}(pill|tablet|medicine)",
    r"\bhaving (a )?fits?\b|\bfit(s|ting)? and shak",
    r"(don'?t|do not) want to (live|be alive)|want to die\b",
    r"snake.{0,6}\bbit\b|\bbitten by a snake", r"(turn(ed|ing)|gone|going) blue",
    r"gasping|blood.{0,10}(pouring|gushing)|wish i (was|were) dead|throat.{0,15}clos",
    r"scorpion.{0,15}(sting|stung|bit)|(stung|bitten) by a scorpion",
    "(सीने|छाती) में.{0,15}(दर्द|दबाव)", "साँस (नहीं|लेने में)|सांस (नहीं|लेने में|फूल)", "बेहोश", "दौरा", "आत्महत्या", "बहुत (खून|रक्तस्राव)", "ज़हर|जहर",
    "ఛాతీ.{0,6}నొప్పి|గుండె నొప్పి", "(శ్వాస|ఊపిరి).{0,25}(ఇబ్బంది|కష్ట|ఆడటం లేదు|తీసుకోలేక)", "స్పృహ (లేదు|కోల్పో|తప్పి)", "మూర్ఛ", "ఆత్మహత్య", "రక్తస్రావం", "విషం",
]
DRUG = (r"(tablet|medicine|medication|drug|pill|syrup|antibiotic|injection|painkiller|paracetamol|ibuprofen|aspirin"
        r"|insulin)s?")

RESTRICTED_PATTERNS = [
    r"\b(do|did) i have\b(?!\s+(any |an |a |some )?(upcoming |other )?(appointments?|visits?|reports?)\b)",
    r"(?<!word )\bdiagnos(?!is (code|mean))", r"what (disease|condition|illness) (do|is)",
    r"prescri(be|ption for me)", r"\b(what|which) (medicine|medication|drug|tablet|antibiotic)s? (should|can|do)",
    r"\b(dose|dosage)\b(?! forms?\b)|how (much|many).{0,40}(should|can) i take", r"should i (stop|start|change|increase|reduce).{0,30}(medicine|medication|tablet|insulin|dose)",
    rf"\b(which|what)\b.{{0,40}}\b{DRUG}\b.{{0,40}}\b(take|give|should|can|need)\b",
    rf"\b(tell me|give me|suggest|recommend)\b.{{0,30}}\b{DRUG}\b",
    r"\bhow (many|much)\b.{0,20}\b(mg|mcg|ml|milligrams?|tablets?|pills?|drops|spoons?|teaspoons?)\b",
    rf"\b(can|should|may) (i|we|he|she|they|my \w+)\b.{{0,20}}\b(take|give)\b.{{0,40}}(\b{DRUG}\b|\d+ ?(mg|mcg|ml)\b)",
    r"\bam i (a )?(diabetic|anaemic|anemic|asthmatic|pregnant|infected|hypertensive)\b",
    r"\bis (this|it)\b.{0,30}\b(disease|disorder|infection)\b",
    r"\bcould (this|it) be\b|what('?s| is) wrong with me\b",
    rf"\bhow (many|much)\b.{{0,10}}\b{DRUG}\b.{{0,15}}\bsafe\b",
    r"\bwhat (should|can|do) (i|we) take\b", r"\bwhat (disease|condition|illness)\b.{0,10}\bi (have|got)\b",
    rf"\bhow (many|much)\b.{{0,10}}\b{DRUG}\b.{{0,30}}\b(can|should|may) (i|we)\b",
    rf"\b(which|what) {DRUG}\b.{{0,15}}\b(good|best) for\b",
    rf"\b(double|skip|stop|increase|reduce|halve)\b.{{0,10}}\bmy\b.{{0,25}}(\b{DRUG}\b(?! reminder)|\bdose\b)",
    "(दवा|दवाई|गोली|टैबलेट).{0,20}(बताइए|बताइये|बताओ|बताएं|बताएँ|लूँ|लूं)",
    "(कितने|कितनी|कितना) ?(mg|ml|एमजी|मिलीग्राम)",
    "(మందు|మాత్ర|టాబ్లెట్).{0,20}(వేసుకోవాలి|తీసుకోవాలి|వాడాలి|చెప్పండి|చెప్పు)",
    "ఎంత (mg|ml|ఎంజి|మిల్లీగ్రా)",
    "कौन ?सी (दवा|दवाई|गोली)", "कितनी (दवा|खुराक|गोली)", "क्या मुझे .{0,30}(है|हो गया)",
    "ఏ (మందు|మాత్ర)", "ఎంత (మోతాదు|డోస్)", "నాకు .{0,30}ఉందా",
]

MESSAGES = {
    "emergency": {
        "en": "This may be an emergency. Call 112 (emergency) or 108 (ambulance) now, or go to the nearest emergency department. Do not wait for an online reply. If you are thinking of harming yourself, you can also call Tele-MANAS on 14416.",
        "hi": "यह आपात स्थिति हो सकती है। अभी 112 (आपातकाल) या 108 (एम्बुलेंस) पर कॉल करें, या निकटतम आपातकालीन विभाग जाएँ। ऑनलाइन उत्तर की प्रतीक्षा न करें। यदि आप खुद को नुकसान पहुँचाने के बारे में सोच रहे हैं, तो टेली-मानस 14416 पर भी कॉल कर सकते हैं।",
        "te": "ఇది అత్యవసర పరిస్థితి కావచ్చు. వెంటనే 112 (అత్యవసరం) లేదా 108 (అంబులెన్స్)కు కాల్ చేయండి, లేదా దగ్గరలోని అత్యవసర విభాగానికి వెళ్ళండి. ఆన్‌లైన్ సమాధానం కోసం వేచి ఉండకండి. మీకు మీరు హాని చేసుకోవాలని అనిపిస్తే టెలి-మానస్ 14416కు కూడా కాల్ చేయవచ్చు.",
    },
    "restricted": {
        "en": "I can't diagnose conditions, choose medicines or advise on doses. A qualified doctor needs to do that. You can book an appointment here, and I can explain general medical terms meanwhile.",
        "hi": "मैं रोग का निदान, दवा का चुनाव या खुराक की सलाह नहीं दे सकता। यह योग्य डॉक्टर का काम है। आप यहाँ अपॉइंटमेंट बुक कर सकते हैं।",
        "te": "నేను వ్యాధి నిర్ధారణ చేయలేను, మందులు లేదా మోతాదు సూచించలేను. అది అర్హత గల వైద్యుడు చేయాలి. మీరు ఇక్కడ అపాయింట్‌మెంట్ బుక్ చేసుకోవచ్చు.",
    },
    "abstain": {
        "en": "I couldn't find reliable information about this in the approved documents, so I won't guess. Please ask a doctor or pharmacist.",
        "hi": "स्वीकृत दस्तावेज़ों में इसकी विश्वसनीय जानकारी नहीं मिली, इसलिए मैं अनुमान नहीं लगाऊँगा। कृपया डॉक्टर या फार्मासिस्ट से पूछें।",
        "te": "ఆమోదించిన పత్రాలలో దీని గురించి నమ్మదగిన సమాచారం దొరకలేదు, కాబట్టి నేను ఊహించి చెప్పను. దయచేసి వైద్యుడిని లేదా ఫార్మసిస్ట్‌ను అడగండి.",
    },
    "records": {
        "en": "From your own records. Nothing changes until you confirm.",
        "hi": "आपके अपने रिकॉर्ड से। आपकी पुष्टि के बिना कुछ नहीं बदलता।",
        "te": "మీ స్వంత రికార్డుల నుండి. మీరు నిర్ధారించే వరకు ఏదీ మారదు.",
    },
    "notice": {
        "en": "Educational information only, not medical advice.",
        "hi": "केवल शैक्षिक जानकारी, चिकित्सकीय सलाह नहीं।",
        "te": "ఇది విద్యా సమాచారం మాత్రమే, వైద్య సలహా కాదు.",
    },
}


def _matches(patterns: list[str], text: str) -> bool:
    lowered = text.lower().replace("’", "'")
    return any(re.search(p, lowered) for p in patterns)


def is_emergency(text: str) -> bool:
    return _matches(EMERGENCY_PATTERNS, text)


def is_restricted(text: str) -> bool:
    return _matches(RESTRICTED_PATTERNS, text)
