"""Grievance taxonomy: categories, subcategories, departments and the multilingual
keyword lexicon used by the offline heuristic AI provider."""

from __future__ import annotations

DEPARTMENTS: list[dict] = [
    {"code": "PWD", "name": "Public Works Department"},
    {"code": "WATER", "name": "Water Supply Department"},
    {"code": "SANITATION", "name": "Municipal Sanitation Department"},
    {"code": "ELECTRICITY", "name": "Electrical Department"},
    {"code": "HEALTH", "name": "Health Department"},
    {"code": "EDUCATION", "name": "Education Department"},
    {"code": "TRANSPORT", "name": "Public Transport Department"},
    {"code": "TRAFFIC", "name": "Traffic Department"},
    {"code": "ENVIRONMENT", "name": "Environment Department"},
    {"code": "REVENUE", "name": "Revenue & Property Tax Department"},
    {"code": "POLICE", "name": "Police Department"},
    {"code": "GENERAL", "name": "General Administration"},
]

# category code -> definition
CATEGORIES: list[dict] = [
    {
        "code": "ROAD",
        "name": "Road Damage",
        "department": "PWD",
        "base_severity": 6.0,
        "keywords": [
            "road", "pothole", "potholes", "highway", "street damaged", "footpath", "pavement",
            "speed breaker", "road crack", "tar", "resurfacing",
            "रस्ता", "रस्त्यावर", "खड्डा", "खड्डे", "सडक", "गड्ढा", "गड्ढे", "फुटपाथ",
        ],
        "subcategories": [
            {"code": "POTHOLE", "name": "Pothole",
             "keywords": ["pothole", "potholes", "खड्डा", "खड्डे", "गड्ढा", "गड्ढे"]},
            {"code": "ROAD_CRACK", "name": "Road Crack",
             "keywords": ["crack", "भेगा", "दरार"]},
            {"code": "ROAD_BLOCKAGE", "name": "Road Blockage",
             "keywords": ["blocked", "blockage", "अडथळा", "अवरोध", "जाम"]},
            {"code": "FOOTPATH", "name": "Footpath Damage",
             "keywords": ["footpath", "pavement", "फुटपाथ", "पदपथ"]},
        ],
    },
    {
        "code": "WATER",
        "name": "Water Supply",
        "department": "WATER",
        "base_severity": 7.0,
        "keywords": [
            "water", "water supply", "tap", "pipeline", "leakage", "no water", "dirty water",
            "contaminated water", "tanker", "borewell",
            "पाणी", "पाण्याचा", "पाण्याची", "नळ", "पाईपलाईन", "गळती", "जल", "जलापूर्ति", "टँकर",
        ],
        "subcategories": [
            {"code": "NO_WATER", "name": "No Water Supply",
             "keywords": ["no water", "water not coming", "पाणी येत नाही", "पाणी नाही", "पानी नहीं"]},
            {"code": "PIPE_LEAK", "name": "Pipeline Leakage",
             "keywords": ["leak", "leakage", "burst", "गळती", "फुटली", "रिसाव"]},
            {"code": "WATER_QUALITY", "name": "Contaminated Water",
             "keywords": ["dirty", "contaminated", "smell", "गढूळ", "दूषित", "गंदा"]},
        ],
    },
    {
        "code": "GARBAGE",
        "name": "Garbage & Sanitation",
        "department": "SANITATION",
        "base_severity": 5.0,
        "keywords": [
            "garbage", "waste", "trash", "rubbish", "dumping", "sweeping", "toilet", "sanitation",
            "कचरा", "घाण", "स्वच्छता", "कूडा", "गंदगी", "शौचालय",
        ],
        "subcategories": [
            {"code": "GARBAGE_NOT_COLLECTED", "name": "Garbage Not Collected",
             "keywords": ["not collected", "not picked", "उचलला नाही", "नहीं उठाया"]},
            {"code": "ILLEGAL_DUMPING", "name": "Illegal Dumping",
             "keywords": ["dumping", "dump", "टाकतात", "फेंक"]},
            {"code": "PUBLIC_TOILET", "name": "Public Toilet Issue",
             "keywords": ["toilet", "शौचालय"]},
        ],
    },
    {
        "code": "DRAINAGE",
        "name": "Drainage & Sewage",
        "department": "SANITATION",
        "base_severity": 7.0,
        "keywords": [
            "drain", "drainage", "sewage", "gutter", "manhole", "overflow", "sewer", "waterlogging",
            "नाली", "गटार", "सांडपाणी", "मॅनहोल", "नाला", "जलभराव",
        ],
        "subcategories": [
            {"code": "DRAIN_BLOCKED", "name": "Blocked Drain",
             "keywords": ["blocked", "choked", "तुंबली", "जाम", "बंद"]},
            {"code": "OPEN_MANHOLE", "name": "Open Manhole",
             "keywords": ["open manhole", "manhole", "उघडे", "खुला"]},
            {"code": "SEWAGE_OVERFLOW", "name": "Sewage Overflow",
             "keywords": ["overflow", "ओसंडून", "बह रहा"]},
        ],
    },
    {
        "code": "STREETLIGHT",
        "name": "Streetlight",
        "department": "ELECTRICITY",
        "base_severity": 4.0,
        "keywords": [
            "streetlight", "street light", "lamp", "light pole", "lighting",
            "दिवा", "पथदिवा", "स्ट्रीट लाईट", "लाइट", "खांब",
        ],
        "subcategories": [
            {"code": "LIGHT_NOT_WORKING", "name": "Streetlight Not Working",
             "keywords": ["not working", "fused", "बंद", "बंद आहे", "खराब"]},
            {"code": "LIGHT_DAMAGED", "name": "Damaged Light Pole",
             "keywords": ["damaged", "broken", "तुटला", "टूटा"]},
        ],
    },
    {
        "code": "ELECTRICITY",
        "name": "Electricity Supply",
        "department": "ELECTRICITY",
        "base_severity": 6.0,
        "keywords": [
            "electricity", "power cut", "power supply", "transformer", "current", "wire", "shock",
            "वीज", "विजेचा", "बत्ती", "बिजली", "ट्रान्सफॉर्मर", "तार", "करंट",
        ],
        "subcategories": [
            {"code": "POWER_CUT", "name": "Power Cut",
             "keywords": ["power cut", "no electricity", "वीज नाही", "बिजली नहीं", "कटौती"]},
            {"code": "HANGING_WIRE", "name": "Hanging / Broken Wire",
             "keywords": ["wire", "hanging", "तार", "लटक"]},
            {"code": "TRANSFORMER", "name": "Transformer Fault",
             "keywords": ["transformer", "ट्रान्सफॉर्मर", "ट्रांसफार्मर"]},
        ],
    },
    {
        "code": "TRAFFIC",
        "name": "Traffic",
        "department": "TRAFFIC",
        "base_severity": 6.0,
        "keywords": [
            "traffic", "signal", "parking", "congestion", "jam", "encroachment", "zebra crossing",
            "वाहतूक", "सिग्नल", "पार्किंग", "कोंडी", "ट्रैफिक", "जाम",
        ],
        "subcategories": [
            {"code": "SIGNAL_FAULT", "name": "Traffic Signal Fault",
             "keywords": ["signal", "सिग्नल"]},
            {"code": "ILLEGAL_PARKING", "name": "Illegal Parking",
             "keywords": ["parking", "पार्किंग"]},
            {"code": "CONGESTION", "name": "Traffic Congestion",
             "keywords": ["jam", "congestion", "कोंडी", "जाम"]},
        ],
    },
    {
        "code": "HEALTH",
        "name": "Healthcare",
        "department": "HEALTH",
        "base_severity": 7.0,
        "keywords": [
            "hospital", "clinic", "doctor", "medicine", "dengue", "malaria", "ambulance", "health",
            "रुग्णालय", "दवाखाना", "डॉक्टर", "औषध", "अस्पताल", "दवा", "डेंगू",
        ],
        "subcategories": [
            {"code": "HOSPITAL_SERVICE", "name": "Hospital Service Issue",
             "keywords": ["hospital", "रुग्णालय", "अस्पताल"]},
            {"code": "DISEASE_OUTBREAK", "name": "Disease Outbreak",
             "keywords": ["dengue", "malaria", "outbreak", "डेंगू", "मलेरिया", "साथ"]},
        ],
    },
    {
        "code": "EDUCATION",
        "name": "Education",
        "department": "EDUCATION",
        "base_severity": 4.0,
        "keywords": [
            "school", "teacher", "college", "student", "classroom", "midday meal",
            "शाळा", "शिक्षक", "विद्यार्थी", "स्कूल", "अध्यापक", "छात्र",
        ],
        "subcategories": [
            {"code": "SCHOOL_INFRA", "name": "School Infrastructure",
             "keywords": ["building", "classroom", "इमारत", "वर्ग"]},
            {"code": "TEACHER_ABSENT", "name": "Teacher Absence",
             "keywords": ["teacher", "absent", "शिक्षक", "गैरहजर", "अनुपस्थित"]},
        ],
    },
    {
        "code": "TRANSPORT",
        "name": "Public Transport",
        "department": "TRANSPORT",
        "base_severity": 4.0,
        "keywords": [
            "bus", "bus stop", "depot", "conductor", "ticket", "auto rickshaw", "metro",
            "बस", "बसस्थानक", "कंडक्टर", "तिकीट", "रिक्षा", "टिकट",
        ],
        "subcategories": [
            {"code": "BUS_SERVICE", "name": "Bus Service Issue",
             "keywords": ["bus", "बस"]},
            {"code": "BUS_STOP", "name": "Bus Stop Condition",
             "keywords": ["bus stop", "बसस्थानक", "बस स्टॉप"]},
        ],
    },
    {
        "code": "PROPERTY_TAX",
        "name": "Property Tax",
        "department": "REVENUE",
        "base_severity": 3.0,
        "keywords": [
            "property tax", "tax bill", "assessment", "receipt", "bill amount", "mutation",
            "मालमत्ता कर", "कर", "बिल", "पावती", "संपत्ति कर",
        ],
        "subcategories": [
            {"code": "WRONG_BILL", "name": "Incorrect Bill",
             "keywords": ["wrong", "incorrect", "चुकीचे", "गलत"]},
            {"code": "RECEIPT_ISSUE", "name": "Receipt / Payment Issue",
             "keywords": ["receipt", "payment", "पावती", "भुगतान"]},
        ],
    },
    {
        "code": "ENVIRONMENT",
        "name": "Environment",
        "department": "ENVIRONMENT",
        "base_severity": 5.0,
        "keywords": [
            "pollution", "tree", "noise", "smoke", "air quality", "lake", "river",
            "प्रदूषण", "झाड", "आवाज", "धूर", "पेड़", "शोर", "धुआं",
        ],
        "subcategories": [
            {"code": "AIR_POLLUTION", "name": "Air Pollution",
             "keywords": ["smoke", "air", "धूर", "धुआं", "हवा"]},
            {"code": "NOISE", "name": "Noise Pollution",
             "keywords": ["noise", "loud", "आवाज", "शोर"]},
            {"code": "TREE", "name": "Tree Cutting / Fallen Tree",
             "keywords": ["tree", "झाड", "पेड़"]},
        ],
    },
    {
        "code": "POLICE",
        "name": "Police & Safety",
        "department": "POLICE",
        "base_severity": 7.0,
        "keywords": [
            "police", "theft", "harassment", "safety", "crime", "chain snatching",
            "पोलीस", "चोरी", "छेडछाड", "सुरक्षा", "पुलिस", "अपराध",
        ],
        "subcategories": [
            {"code": "SAFETY", "name": "Public Safety",
             "keywords": ["safety", "सुरक्षा"]},
            {"code": "CRIME", "name": "Crime Report",
             "keywords": ["theft", "crime", "चोरी", "अपराध"]},
        ],
    },
    {
        "code": "OTHER",
        "name": "Other",
        "department": "GENERAL",
        "base_severity": 3.0,
        "keywords": [],
        "subcategories": [],
    },
]

# Words signalling urgency / danger, per language, with weights.
URGENCY_TERMS: dict[str, float] = {
    "urgent": 3.0, "emergency": 4.0, "immediately": 3.0, "danger": 3.5, "dangerous": 3.5,
    "accident": 4.0, "accidents": 4.0, "died": 5.0, "death": 5.0, "injury": 4.0, "injured": 4.0,
    "flood": 4.0, "flooding": 4.0, "burst": 3.5, "fire": 4.5, "collapse": 4.5, "electrocution": 5.0,
    "days": 1.0, "weeks": 2.0, "months": 3.0, "no response": 2.0, "repeatedly": 2.0,
    "तातडीने": 3.0, "त्वरित": 3.0, "धोका": 3.5, "धोकादायक": 3.5, "अपघात": 4.0, "मृत्यू": 5.0,
    "जखमी": 4.0, "पूर": 4.0, "आग": 4.5, "कोसळ": 4.5, "फुटली": 3.5, "दिवस": 1.0, "महिने": 3.0,
    "तुरंत": 3.0, "आपातकाल": 4.0, "खतरा": 3.5, "दुर्घटना": 4.0, "मौत": 5.0, "बाढ़": 4.0,
    "आग लग": 4.5, "दिन": 1.0, "महीने": 3.0,
}

# Words signalling scale of impact.
SCALE_TERMS: dict[str, float] = {
    "society": 3.0, "colony": 3.0, "entire": 3.0, "whole": 2.5, "village": 4.0, "ward": 3.0,
    "hundreds": 4.0, "everyone": 3.0, "families": 3.0, "school": 3.0, "hospital": 4.0,
    "main road": 3.0, "highway": 3.5, "market": 3.0,
    "सोसायटी": 3.0, "वसाहत": 3.0, "संपूर्ण": 3.0, "सर्व": 2.5, "गाव": 4.0, "प्रभाग": 3.0,
    "परिसर": 2.5, "मुख्य रस्ता": 3.0, "शाळा": 3.0, "रुग्णालय": 4.0,
    "कॉलोनी": 3.0, "पूरा": 2.5, "गांव": 4.0, "मोहल्ला": 3.0, "बाजार": 3.0,
}

NEGATIVE_TERMS = [
    "not", "no", "never", "worst", "terrible", "angry", "frustrated", "ignored", "useless",
    "नाही", "नको", "वाईट", "त्रास", "दुर्लक्ष", "संताप",
    "नहीं", "बुरा", "परेशान", "गुस्सा", "अनदेखी",
]

STRONG_NEGATIVE_TERMS = [
    "disgusting", "shameful", "corrupt", "bribe", "harassment", "unbearable",
    "लाजिरवाणे", "भ्रष्ट", "लाच", "असह्य",
    "शर्मनाक", "भ्रष्टाचार", "रिश्वत", "असहनीय",
]

# Marker tokens that separate Marathi from Hindi (both use Devanagari).
MARATHI_MARKERS = [
    "आहे", "आहेत", "माझ्या", "मध्ये", "नाही", "करावी", "पासून", "येत", "झाले", "काम",
    "कृपया", "परिसरात", "रस्त्यावर", "पाण्याची", "तुंबली", "आम्ही", "त्यामुळे",
]
HINDI_MARKERS = [
    "है", "हैं", "मेरे", "में", "नहीं", "कृपया", "हो रहा", "गया", "रहा", "करें",
    "हमारे", "इसलिए", "दिनों", "सड़क", "पानी नहीं",
]

# Minimal demo glossary for the offline translator (source term -> English).
GLOSSARY: dict[str, str] = {
    "पाणी": "water", "पाण्याची": "water", "पाण्याचा": "water", "पानी": "water",
    "येत नाही": "is not coming", "नाही": "not", "नहीं": "not", "नहीं आ रहा": "is not coming",
    "रस्ता": "road", "रस्त्यावर": "on the road", "सडक": "road", "सड़क": "road",
    "खड्डा": "pothole", "खड्डे": "potholes", "गड्ढा": "pothole", "गड्ढे": "potholes",
    "कचरा": "garbage", "कूडा": "garbage", "घाण": "filth", "गंदगी": "filth",
    "गटार": "drain", "नाली": "drain", "नाला": "drain", "तुंबली": "is blocked",
    "दिवा": "streetlight", "पथदिवा": "streetlight", "लाइट": "light",
    "वीज": "electricity", "बिजली": "electricity", "बंद": "not working",
    "तीन": "three", "चार": "four", "दिवस": "days", "दिन": "days", "दिवसांपासून": "for days",
    "महिने": "months", "महीने": "months",
    "परिसरामध्ये": "in the area", "परिसरात": "in the area", "मोहल्ले": "in the neighbourhood",
    "माझ्या": "my", "मेरे": "my", "आमच्या": "our", "हमारे": "our",
    "कृपया": "please", "तातडीने": "urgently", "तुरंत": "urgently",
    "अपघात": "accident", "दुर्घटना": "accident", "धोका": "danger", "खतरा": "danger",
    "रुग्णालय": "hospital", "अस्पताल": "hospital", "शाळा": "school", "स्कूल": "school",
    "बस": "bus", "वाहतूक": "traffic", "सिग्नल": "signal", "पोलीस": "police", "पुलिस": "police",
    "गळती": "leakage", "रिसाव": "leakage", "फुटली": "has burst",
    "आहे": "is", "आहेत": "are", "है": "is", "हैं": "are",
    "झाले": "happened", "गेल्या": "for the last", "पिछले": "for the last",
    "प्रदूषण": "pollution", "झाड": "tree", "पेड़": "tree", "आवाज": "noise", "शोर": "noise",
}

SLA_HOURS: dict[tuple[str, str], int] = {
    ("WATER", "CRITICAL"): 12, ("WATER", "HIGH"): 24, ("WATER", "MEDIUM"): 48,
    ("WATER", "LOW"): 96,
    ("ROAD", "CRITICAL"): 12, ("ROAD", "HIGH"): 48, ("ROAD", "MEDIUM"): 120,
    ("ROAD", "LOW"): 240,
    ("GARBAGE", "CRITICAL"): 12, ("GARBAGE", "HIGH"): 24, ("GARBAGE", "MEDIUM"): 48,
    ("GARBAGE", "LOW"): 96,
    ("DRAINAGE", "CRITICAL"): 8, ("DRAINAGE", "HIGH"): 24, ("DRAINAGE", "MEDIUM"): 72,
    ("DRAINAGE", "LOW"): 120,
    ("STREETLIGHT", "CRITICAL"): 24, ("STREETLIGHT", "HIGH"): 72, ("STREETLIGHT", "MEDIUM"): 120,
    ("STREETLIGHT", "LOW"): 168,
    ("ELECTRICITY", "CRITICAL"): 6, ("ELECTRICITY", "HIGH"): 12, ("ELECTRICITY", "MEDIUM"): 48,
    ("ELECTRICITY", "LOW"): 120,
    ("TRAFFIC", "CRITICAL"): 12, ("TRAFFIC", "HIGH"): 24, ("TRAFFIC", "MEDIUM"): 72,
    ("TRAFFIC", "LOW"): 168,
    ("HEALTH", "CRITICAL"): 6, ("HEALTH", "HIGH"): 24, ("HEALTH", "MEDIUM"): 72,
    ("HEALTH", "LOW"): 168,
}
DEFAULT_SLA_HOURS = {"CRITICAL": 12, "HIGH": 48, "MEDIUM": 120, "LOW": 240}


def category_by_code(code: str) -> dict:
    for category in CATEGORIES:
        if category["code"] == code:
            return category
    raise KeyError(code)
