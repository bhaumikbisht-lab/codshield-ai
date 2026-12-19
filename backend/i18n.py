"""User-facing strings in English (default), Hindi and Marathi.

The merchant using this may not read English comfortably, and the
customer receiving a verification message definitely may not. So every
reason, action label and next-step message exists in all three
languages. English is the default; `lang` picks the rest.
"""

STRINGS = {
    "en": {
        "past_rto_many": "{n} past RTOs - repeat return pattern",
        "past_rto_one": "1 past RTO",
        "mismatch": "Pincode {pincode} does not belong to {city} - mismatch",
        "fix_mismatch": "Confirm the correct pincode/city with the customer",
        "incomplete": "Address is incomplete ({missing} missing)",
        "house_missing": "house/flat number",
        "street_missing": "street/area",
        "fix_address": "Ask for house/flat number and street/area",
        "phone_invalid": "Phone number looks invalid",
        "fix_phone": "Take a correct 10-digit mobile number and verify by OTP/call",
        "phone_repeat": "This number has repeat-cancelled before",
        "fix_repeat": "Call and confirm the order",
        "first_high": "First order and value Rs {value} (above Rs 3,000)",
        "gibberish": "Name looks like gibberish/random letters",
        "fix_name": "Confirm the customer's real full name",
        "landmark_missing": "No landmark in the address",
        "fix_landmark": "Ask for a nearby landmark (temple, school, shop...)",
        "no_risk": "No risk signal found",
        "action_ship": "Ship it",
        "action_call_verify": "Call and verify",
        "action_partial_prepaid": "Ask partial prepaid, rest COD",
        "action_hold": "Hold it",
        "next_ship": "Ship the order. No extra verification needed.",
        "next_call": (
            "Before dispatch, confirm address and COD amount on call/WhatsApp: "
            "'Hello, confirming your Rs {value} COD order. Will cash/UPI be "
            "ready at delivery?'"
        ),
        "next_prepaid": (
            "Send the customer a Rs {prepaid} partial-prepaid payment link "
            "(Razorpay/UPI); the remaining Rs {remaining} stays COD. A small "
            "prepaid commitment filters fake orders without asking a genuine "
            "customer for full advance."
        ),
        "next_hold": (
            "Hold the order. Do not ship without call verification - at this "
            "score the expected RTO loss is higher than the shipping cost."
        ),
    },
    "hi": {
        "past_rto_many": "पहले {n} RTO हुए हैं - बार-बार वापसी का पैटर्न",
        "past_rto_one": "पहले 1 RTO हुआ है",
        "mismatch": "पिनकोड {pincode} {city} का नहीं लगता - मेल नहीं खाता",
        "fix_mismatch": "ग्राहक से सही पिनकोड/शहर की पुष्टि करें",
        "incomplete": "पता अधूरा है ({missing} नहीं है)",
        "house_missing": "मकान/फ्लैट नंबर",
        "street_missing": "गली/क्षेत्र",
        "fix_address": "मकान/फ्लैट नंबर और गली/क्षेत्र माँगें",
        "phone_invalid": "फ़ोन नंबर गलत लग रहा है",
        "fix_phone": "सही 10 अंकों का मोबाइल नंबर लें और OTP/कॉल से सत्यापित करें",
        "phone_repeat": "यह नंबर पहले बार-बार रद्द कर चुका है",
        "fix_repeat": "कॉल करके ऑर्डर की पुष्टि करें",
        "first_high": "पहला ऑर्डर और कीमत ₹{value} (₹3,000 से अधिक)",
        "gibberish": "नाम बेतरतीब अक्षरों जैसा लग रहा है",
        "fix_name": "ग्राहक का असली पूरा नाम पुष्टि करें",
        "landmark_missing": "पते में कोई पहचान-चिह्न (लैंडमार्क) नहीं है",
        "fix_landmark": "पास का लैंडमार्क माँगें (मंदिर, स्कूल, दुकान...)",
        "no_risk": "कोई जोखिम संकेत नहीं मिला",
        "action_ship": "भेज दें",
        "action_call_verify": "कॉल करके सत्यापित करें",
        "action_partial_prepaid": "आंशिक प्रीपेड माँगें, बाकी COD",
        "action_hold": "रोककर रखें",
        "next_ship": "ऑर्डर भेज दें। अतिरिक्त सत्यापन की ज़रूरत नहीं है।",
        "next_call": (
            "भेजने से पहले कॉल/WhatsApp पर पता और COD राशि की पुष्टि करें: "
            "'नमस्ते, आपके ₹{value} के COD ऑर्डर की पुष्टि करनी थी। डिलीवरी पर "
            "नकद/UPI तैयार रहेगा?'"
        ),
        "next_prepaid": (
            "ग्राहक को ₹{prepaid} का आंशिक-प्रीपेड पेमेंट लिंक भेजें "
            "(Razorpay/UPI); बाकी ₹{remaining} डिलीवरी पर COD रहेगा। छोटी सी "
            "प्रीपेड राशि फर्जी ऑर्डर छाँट देती है और असली ग्राहक को पूरा "
            "एडवांस नहीं देना पड़ता।"
        ),
        "next_hold": (
            "ऑर्डर रोककर रखें। कॉल सत्यापन के बिना न भेजें - इस स्कोर पर "
            "अपेक्षित RTO नुकसान शिपिंग लागत से अधिक है।"
        ),
    },
    "mr": {
        "past_rto_many": "यापूर्वी {n} RTO झाले आहेत - वारंवार परत येण्याचा पॅटर्न",
        "past_rto_one": "यापूर्वी 1 RTO झाला आहे",
        "mismatch": "पिनकोड {pincode} {city} चा वाटत नाही - जुळत नाही",
        "fix_mismatch": "ग्राहकाकडून बरोबर पिनकोड/शहर निश्चित करा",
        "incomplete": "पत्ता अपूर्ण आहे ({missing} नाही)",
        "house_missing": "घर/फ्लॅट क्रमांक",
        "street_missing": "रस्ता/परिसर",
        "fix_address": "घर/फ्लॅट क्रमांक आणि रस्ता/परिसर मागा",
        "phone_invalid": "फोन नंबर चुकीचा वाटतो",
        "fix_phone": "बरोबर 10 अंकी मोबाईल नंबर घ्या आणि OTP/कॉलने तपासा",
        "phone_repeat": "हा नंबर यापूर्वी वारंवार रद्द केला आहे",
        "fix_repeat": "कॉल करून ऑर्डर निश्चित करा",
        "first_high": "पहिली ऑर्डर आणि किंमत ₹{value} (₹3,000 पेक्षा जास्त)",
        "gibberish": "नाव अर्थहीन अक्षरांसारखे वाटते",
        "fix_name": "ग्राहकाचे खरे पूर्ण नाव निश्चित करा",
        "landmark_missing": "पत्त्यात खूण (लँडमार्क) नाही",
        "fix_landmark": "जवळची खूण मागा (मंदिर, शाळा, दुकान...)",
        "no_risk": "धोक्याचा कोणताही संकेत मिळाला नाही",
        "action_ship": "पाठवा",
        "action_call_verify": "कॉल करून तपासा",
        "action_partial_prepaid": "अंशतः प्रीपेड मागा, बाकी COD",
        "action_hold": "थांबवून ठेवा",
        "next_ship": "ऑर्डर पाठवा. जास्त तपासणीची गरज नाही.",
        "next_call": (
            "पाठवण्यापूर्वी कॉल/WhatsApp वर पत्ता आणि COD रक्कम निश्चित करा: "
            "'नमस्कार, तुमच्या ₹{value} च्या COD ऑर्डरची खात्री करायची होती. "
            "डिलिव्हरीवेळी रोख/UPI तयार असेल का?'"
        ),
        "next_prepaid": (
            "ग्राहकाला ₹{prepaid} ची अंशतः-प्रीपेड पेमेंट लिंक पाठवा "
            "(Razorpay/UPI); उरलेले ₹{remaining} डिलिव्हरीवर COD राहील. लहान "
            "प्रीपेड रक्कम बनावट ऑर्डर गाळते आणि खऱ्या ग्राहकाला पूर्ण "
            "ॲडव्हान्स द्यावा लागत नाही."
        ),
        "next_hold": (
            "ऑर्डर थांबवून ठेवा. कॉल तपासणीशिवाय पाठवू नका - या स्कोअरवर "
            "अपेक्षित RTO तोटा शिपिंग खर्चापेक्षा जास्त आहे."
        ),
    },
}

SUPPORTED = tuple(STRINGS)


def strings(lang: str) -> dict:
    return STRINGS.get((lang or "en").lower(), STRINGS["en"])
