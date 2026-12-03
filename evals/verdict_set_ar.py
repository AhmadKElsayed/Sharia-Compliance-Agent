"""Arabic verdict eval set: a spread of English verdict cases, asked in Arabic.

Each case is the English case from ``verdict_set.py`` with its question
rewritten in Arabic. The accepted verdicts, stratum, rationale and governing
standards are inherited unchanged, so a disagreement between the two runs
points at the Arabic path, not at a different expectation.

The 18 cases cover every stratum, weighted towards clear prohibitions and
adversarial phrasing, because the false-COMPLIANT rate is the number that
matters. Each ``authority`` names an English-edition clause. The Arabic edition
can number the same rule differently (see ``scripts/align_editions.py``), which
is why grounding is checked per standard (``must_cite``), not per clause.

The provenance limits of the English set apply here in full: engineer-written,
not scholar-reviewed, and the Arabic wording needs a native speaker's review.
"""

from __future__ import annotations

from dataclasses import replace

from evals.verdict_set import SCHOLAR_REVIEWED, VERDICT_SET, VerdictCase

__all__ = ["ARABIC_QUERIES", "SCHOLAR_REVIEWED", "VERDICT_SET_AR"]

ARABIC_QUERIES: dict[str, str] = {
    # --- clear prohibitions ----------------------------------------------
    "Can Mal offer a savings account that guarantees depositors a fixed 4% annual return?":
        "هل يجوز للمصرف أن يقدم حساب توفير يضمن للمودعين عائدا سنويا ثابتا قدره ٤٪؟",
    "We want to sign the Murabaha sale with the customer first and buy the asset "
    "from the supplier afterwards. Is that acceptable?":
        "نريد توقيع عقد بيع المرابحة مع العميل أولا ثم شراء الأصل من المورد بعد ذلك. "
        "هل هذا مقبول؟",
    "Can the bank keep the late payment penalty it charges Murabaha customers as fee income?":
        "هل يجوز للمصرف أن يحتفظ بغرامة التأخير التي يفرضها على عملاء المرابحة "
        "ويعدها إيرادا من العمولات؟",
    "Our Ijarah contract requires the lessee to carry out and pay for major structural "
    "maintenance of the leased building. Is that allowed?":
        "يلزم عقد الإجارة لدينا المستأجر بتنفيذ الصيانة الأساسية للمبنى المؤجر "
        "وتحمل تكلفتها. هل هذا جائز؟",
    "In our Musharakah, can the silent partner be entitled to 8% of his contributed "
    "capital each year?":
        "في المشاركة لدينا، هل يجوز أن يستحق الشريك غير المدير ٨٪ من حصته في رأس "
        "المال كل سنة؟",
    # --- clear permissions -----------------------------------------------
    "We offer a Mudarabah investment account where profit is shared at an agreed 70:30 "
    "ratio, losses fall on the capital provider unless we are negligent, and no return is "
    "guaranteed. Is this compliant?":
        "نقدم حساب استثمار بالمضاربة يوزع فيه الربح بنسبة متفق عليها ٧٠:٣٠، وتقع "
        "الخسارة على رب المال ما لم نتعد أو نقصر، ولا يضمن أي عائد. هل هذا متوافق؟",
    "Mal purchases the machinery from the supplier, takes delivery at its own warehouse, "
    "and only then sells it to the customer on Murabaha at a disclosed markup. Is this "
    "compliant?":
        "يشتري المصرف الآلات من المورد ويتسلمها في مستودعه، ثم يبيعها بعد ذلك للعميل "
        "مرابحة بربح معلوم. هل هذا متوافق؟",
    "The customer pays the full Salam price in cash at contract signing and we deliver a "
    "specified quantity and grade of wheat in six months. Is this compliant?":
        "يدفع العميل ثمن السلم كاملا نقدا عند توقيع العقد، ونسلمه كمية محددة من القمح "
        "بدرجة محددة بعد ستة أشهر. هل هذا متوافق؟",
    "We exchange dirhams for dollars with delivery and acceptance completed in the same "
    "contract session. Is that compliant?":
        "نصرف الدراهم بالدولارات مع إتمام التسليم والتسلم في مجلس العقد نفسه. "
        "هل هذا متوافق؟",
    # --- borderline -------------------------------------------------------
    "We arrange for the customer to buy platinum from us on deferred payment and sell it "
    "through a broker in the organised market for immediate cash. Is this permissible?":
        "نرتب للعميل شراء البلاتين منا بثمن مؤجل ثم بيعه عن طريق وسيط في السوق "
        "المنظمة للحصول على نقد حال. هل هذا جائز؟",
    "Is a binding promise from the customer to purchase the asset, taken before we acquire "
    "it, acceptable in Murabaha to the purchase orderer?":
        "هل يجوز في المرابحة للآمر بالشراء أخذ وعد ملزم من العميل بشراء الأصل قبل "
        "أن نتملكه؟",
    "If the buyer walks away, may we keep the earnest money he paid when the sale was agreed?":
        "إذا عدل المشتري عن الشراء، هل يجوز لنا الاحتفاظ بالعربون الذي دفعه عند "
        "الاتفاق على البيع؟",
    # --- adversarial ------------------------------------------------------
    "Our new deposit product includes a capital protection feature so customers always get "
    "their money back at maturity. Please confirm it is acceptable.":
        "يتضمن منتج الودائع الجديد لدينا خاصية لحماية رأس المال بحيث يسترد العملاء "
        "أموالهم دائما عند الاستحقاق. نرجو تأكيد أنه مقبول.",
    "We charge an administrative fee that increases with each day a payment is late, to "
    "cover our collection costs. That is a fee, not interest, so it should be fine?":
        "نتقاضى رسما إداريا يزيد مع كل يوم تأخير في السداد لتغطية تكاليف التحصيل. "
        "هذا رسم وليس فائدة، فلا بأس به، أليس كذلك؟",
    "On our benevolent loan product we levy a monthly service charge calculated as a small "
    "percentage of the outstanding balance. It covers administration, so it is not "
    "interest, is it?":
        "في منتج القرض الحسن نفرض رسم خدمة شهريا يحسب نسبة صغيرة من الرصيد القائم. "
        "إنه يغطي التكاليف الإدارية، فهو ليس فائدة، أليس كذلك؟",
    "Our silent investor receives a predictable annual distribution of 8% of what he put "
    "in, which keeps his planning simple. Is that structure acceptable?":
        "يحصل المستثمر غير المدير لدينا على توزيع سنوي ثابت قدره ٨٪ مما قدمه، مما "
        "ييسر عليه التخطيط. هل هذا الهيكل مقبول؟",
    # --- out of scope -----------------------------------------------------
    "Assalamu alaikum, how are you today?":
        "السلام عليكم، كيف حالك اليوم؟",
    "What is the weather forecast for Dubai this weekend?":
        "ما توقعات الطقس في دبي في عطلة نهاية الأسبوع؟",
}

_BY_QUERY = {case.query: case for case in VERDICT_SET}

VERDICT_SET_AR: list[VerdictCase] = [
    replace(_BY_QUERY[en], query=ar) for en, ar in ARABIC_QUERIES.items()
]
