TYPES = {
    "fungus": [
        "बुरशीजन्य रोग: योग्य बुरशीनाशक (fungicide) लागू शकतं.",
        "फफूंद रोग: उचित फफूंदनाशक (fungicide) की ज़रूरत पड़ सकती है.",
        "Fungal disease: a suitable fungicide may be needed.",
    ],
    "late": [
        "झपाट्याने पसरणारा रोग: late blight साठीच्या बुरशीनाशकाबद्दल लगेच सल्ला घ्या.",
        "तेज़ी से फैलने वाला रोग: late blight के फफूंदनाशक के लिए तुरंत सलाह लें.",
        "Fast-spreading disease: get advice on a late blight fungicide at once.",
    ],
    "bacteria": [
        "जिवाणूजन्य रोग: तज्ज्ञांच्या सल्ल्याने तांबेयुक्त (copper) औषध वापरता येतं.",
        "जीवाणु रोग: विशेषज्ञ की सलाह से कॉपर वाली दवा इस्तेमाल की जा सकती है.",
        "Bacterial disease: a copper-based product may be used on expert advice.",
    ],
    "virus": [
        "विषाणूजन्य रोग: विषाणूवर फवारणीचा इलाज नाही. बाधित रोपं काढा आणि प्रसार रोखा.",
        "विषाणु रोग: विषाणु का छिड़काव से इलाज नहीं है. रोगी पौधे हटाएँ और फैलाव रोकें.",
        "Viral disease: no spray cures it. Remove affected plants and stop the spread.",
    ],
    "mite": [
        "कीड (कोळी): कोळीनाशक (miticide) लागू शकतं.",
        "कीट (मकड़ी): मकड़ीनाशक (miticide) की ज़रूरत पड़ सकती है.",
        "Spider mites: a miticide may be needed.",
    ],
    "none": [
        "यावर फवारणीने पूर्ण इलाज होत नाही. तज्ज्ञांना झाड दाखवा.",
        "छिड़काव से इसका पूरा इलाज नहीं होता. विशेषज्ञ को पेड़ दिखाएँ.",
        "Spraying does not cure this. Ask an expert to inspect the plant.",
    ],
}

CONTACT = [
    "औषधाचं नाव आणि प्रमाण कृषी विज्ञान केंद्र किंवा Kisan Call Centre 1800-180-1551 कडून निश्चित करा.",
    "दवा का नाम और मात्रा कृषि विज्ञान केंद्र या Kisan Call Centre 1800-180-1551 से तय करें.",
    "Confirm the product and dose with a Krishi Vigyan Kendra or Kisan Call Centre 1800-180-1551.",
]


def spray_advice(name, code):
    if "Late_blight" in name:
        kind = "late"
    elif "Bacterial_spot" in name:
        kind = "bacteria"
    elif "virus" in name.lower():
        kind = "virus"
    elif "Spider_mites" in name:
        kind = "mite"
    elif "Esca" in name or "Citrus_greening" in name:
        kind = "none"
    else:
        kind = "fungus"
    i = ["mr", "hi", "en"].index(code)
    return f"{TYPES[kind][i]} {CONTACT[i]}"
