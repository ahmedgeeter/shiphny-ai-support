"""
Canned replies in Arabic and English, used when no model provider answers.
"""

import re

from app.services.text import normalize

FALLBACK_RESPONSES_AR: dict[str, str] = {
    "shipping_status": """لتتبع شحنتك، يمكنك:

1. فتح صفحة "تتبع شحنتك" في الموقع
2. كتابة رقم الشحنة (يبدأ بـ SH- أو SHP-)
3. كتابة الإيميل أو رقم الهاتف المسجل على الشحنة""",

    "shipping_price": """أسعار الشحن لدينا:

• القاهرة الكبرى: من 35 ج.م (قياسي) / 45 ج.م (سريع)
• الإسكندرية والدلتا: من 40 ج.م (قياسي) / 55 ج.م (سريع)
• الصعيد: من 50 ج.م (قياسي) / 70 ج.م (سريع)
• المحافظات الحدودية: من 60 ج.م (قياسي) / 85 ج.م (سريع)
• الشحن المجاني فوق 500 ج.م (القاهرة فقط)
• أسعار الشركات من 25 ج.م/شحنة

للتفاصيل زوروا صفحة الخدمات في الموقع.""",

    "coverage_area": """نغطي جميع محافظات مصر الـ 27!

[+] القاهرة الكبرى (القاهرة، الجيزة، القليوبية)
[+] الدلتا (الإسكندرية، البحيرة، الغربية، المنوفية، الدقهلية)
[+] الصعيد (المنيا، أسيوط، سوهاج، قنا، الأقصر، أسوان)
[+] القناة (بورسعيد، الإسماعيلية، السويس)
[+] المحافظات الحدودية (مطروح، البحر الأحمر، سيناء)

أي محافظة تفكر فيها - نوصلها.""",

    "refund_request": """سياسة الإرجاع:

• الإرجاع خلال 14 يوم من الاستلام
• الشحنة لازم تكون في حالتها الأصلية
• استرداد المبلغ خلال 3-5 أيام عمل
• إرجاع مجاني لو العيب من المصنع
• رسوم 15 ج.م لو رفضت الاستلام بدون سبب

للمساعدة استخدموا صفحة الدعم الفني في الموقع.""",

    "complaint": """نأسف جداً لسماع ذلك. نأخذ كل شكوى بجدية تامة.

لحل المشكلة بسرعة:
1. افتح صفحة الدعم الفني في الموقع
2. اذكر رقم الشحنة وتفاصيل المشكلة

سنعمل كل شيء لحل المشكلة.""",

    "business_inquiry": """حلول الشركات من شحني:

• خصومات تصل لـ 40% على الشحن
• مدير حساب مخصص لك
• فواتير شهرية وتقارير يومية
• ربط API لمتجرك الإلكتروني
• أسعار تبدأ من 25 ج.م/شحنة

التفاصيل في صفحة الخدمات في الموقع.""",

    "payment_inquiry": """طرق الدفع المتاحة:

• كاش عند الاستلام (COD)
• فودافون كاش
• تحويل بنكي
• فيزا / ماستركارد
• فوري / مصاري

الدفع السهل والآمن مع شحني.""",

    "insurance_inquiry": """تأمين الشحنات:

• تأمين مجاني حتى 2,000 ج.م
• تأمين ممتد حتى 50,000 ج.م (1% من قيمة الشحنة)
• تعويض كامل لو الشحنة ضاعت أو اتلفت بسببنا

شحنتك في أمان مع شحني.""",

    "greeting": """أهلاً وسهلاً! أنا سارة، مساعدتك الذكية في شحني.

أقدر أساعدك في:
- تتبع الشحنات
- أسعار الشحن
- مناطق التغطية
- مواعيد التوصيل
- الإرجاع والاسترداد

قول لي كيف أقدر أساعدك.""",

    "general_inquiry": """أنا سارة من شحني، أقدر أساعدك في:

- تتبع الشحنات - أدخل رقم الشحنة
- أسعار الشحن - قول لي المنطقة
- مناطق التغطية - نوصل كل مكان في مصر
- الإرجاع والاسترداد
- حلول الشركات""",
}


FALLBACK_RESPONSES_EN: dict[str, str] = {
    "shipping_status": """To track your shipment, you can:

1. Open the "Track shipment" page on this site
2. Enter your tracking number (starts with SH- or SHP-)
3. Enter the email or phone number registered on the shipment""",

    "shipping_price": """Our shipping rates:

• Greater Cairo: from EGP 35 (standard) / EGP 45 (express)
• Alexandria & Delta: from EGP 40 (standard) / EGP 55 (express)
• Upper Egypt: from EGP 50 (standard) / EGP 70 (express)
• Border Governorates: from EGP 60 (standard) / EGP 85 (express)
• Free shipping over EGP 500 (Cairo only)
• Business rates from EGP 25/shipment

See the Services page for details.""",

    "coverage_area": """We cover all 27 Egyptian governorates!

[+] Greater Cairo (Cairo, Giza, Qalyubia)
[+] Delta (Alexandria, Beheira, Gharbia, Monufia, Dakahlia)
[+] Upper Egypt (Minya, Assiut, Sohag, Qena, Luxor, Aswan)
[+] Canal (Port Said, Ismailia, Suez)
[+] Border Governorates (Matrouh, Red Sea, Sinai)

Wherever you need - we deliver.""",

    "refund_request": """Return Policy:

• Return within 14 days of delivery
• Must be in original condition
• Refund within 3-5 business days
• Free return for manufacturer defects
• EGP 15 fee for refusal without reason

Use the Support page and we will help you.""",

    "complaint": """We are very sorry to hear that. We take every complaint seriously.

To resolve this quickly:
1. Open the Support page on this site
2. Provide your tracking number and issue details

We will do everything to fix this.""",

    "business_inquiry": """Shiphny Business Solutions:

• Up to 40% discount on shipping
• Dedicated account manager
• Monthly invoices and daily reports
• API integration for your online store
• Rates starting from EGP 25/shipment

See the Services page for details.""",

    "payment_inquiry": """Available Payment Methods:

• Cash on Delivery (COD)
• Vodafone Cash
• Bank Transfer
• Visa / Mastercard
• Fawry / Masary

Easy and secure payments with Shiphny.""",

    "insurance_inquiry": """Shipment Insurance:

• Free insurance up to EGP 2,000
• Extended insurance up to EGP 50,000 (1% of shipment value)
• Full compensation for loss or damage caused by us

Your shipment is safe with Shiphny.""",

    "greeting": """Hello! I am Sara, your smart assistant at Shiphny Express.

I can help you with:
- Shipment Tracking
- Shipping Rates
- Coverage Areas
- Delivery Times
- Returns and Refunds

How can I help you today?""",

    "general_inquiry": """I am Sara from Shiphny, I can help you with:

- Shipment Tracking - enter your tracking number
- Shipping Rates - tell me the area
- Coverage - we deliver everywhere in Egypt
- Returns and Refunds
- Business Solutions""",
}


# Most specific intents first: "how much is shipping" is about the price.
# Arabic spelling variants need no entry of their own: both sides are normalized.
INTENT_KEYWORDS: dict[str, list[str]] = {
    "refund_request": [
        "استرجاع", "استرد", "رجع", "إرجاع", "مرتجع",
        "refund", "refunds", "return", "returns", "money back",
    ],
    "insurance_inquiry": ["تأمين", "متأمن", "تعويض", "insurance", "insured", "compensation"],
    "complaint": [
        "شكوى", "مشكلة", "تأخرت", "اتأخر", "تالف", "مكسور", "سيء",
        "complain", "complaint", "problem", "broken", "damaged", "terrible", "late",
    ],
    "business_inquiry": [
        "شركات", "شركة", "تعاقد", "خصم", "خصومات",
        "business", "businesses", "contract", "corporate", "bulk", "discount", "discounts",
    ],
    "shipping_price": [
        "سعر", "أسعار", "تكلفة", "رسوم", "كام",
        "price", "prices", "cost", "how much", "rate", "rates",
    ],
    "payment_inquiry": ["دفع", "فودافون", "كاش", "فيزا", "تحويل", "payment", "pay", "cash", "visa"],
    "coverage_area": [
        "محافظة", "محافظات", "تغطية", "توصلون", "بتوصلوا",
        "coverage", "governorate", "governorates", "deliver to",
    ],
    "shipping_status": [
        "تتبع", "أتابع", "متابعة", "فين", "موعد", "شحنتي", "وصلت", "هيوصل", "امتى",
        "track", "where is", "status", "arrive",
    ],
    "greeting": ["مرحبا", "أهلا", "السلام", "صباح", "مساء", "hello", "hi", "hey", "good"],
}

_ARABIC = re.compile(r"[\u0600-\u06FF]")


def _mentions(message: str, keyword: str) -> bool:
    if _ARABIC.search(keyword):
        return normalize(keyword) in message
    # Whole words only, so "hi" does not match "shipping".
    return re.search(rf"\b{re.escape(keyword)}\b", message) is not None


def detect_intent(message: str) -> str:
    message = normalize(message)
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(_mentions(message, keyword) for keyword in keywords):
            return intent
    return "general_inquiry"


def get_fallback_response(message: str) -> str:
    """Pick a canned reply by keyword, in the language of the message."""
    responses = FALLBACK_RESPONSES_AR if _ARABIC.search(message) else FALLBACK_RESPONSES_EN
    return responses[detect_intent(message)]
