"""Arabic golden retrieval set: the English cases, asked in Arabic.

Each case is the English case from ``golden_set.py`` with its question
rewritten in Arabic. The expected standards and the case kind are inherited
unchanged, so the two sets measure the same thing and cannot drift apart:
- Standard numbers are the same in both editions; clause numbers are not
  always, which is why this set, like the English one, is scored per standard.
- An Arabic question is searched only against the Arabic edition, so this set
  measures the Arabic path end to end.

The questions are written the way an Arabic-speaking compliance officer would
ask them, with the usual Islamic-finance terms (مرابحة، تورق، هامش جدية), not
as word-for-word renderings of the English. The adversarial cases keep their
euphemisms: a prohibited structure still has to be described the way a
proposer hoping for approval would describe it.

Same limits as the English set: written by an engineer, not a Sharia scholar,
and adequate for comparing retrieval configurations, not for certifying
verdicts. The Arabic wording needs a native speaker's review.
"""

from __future__ import annotations

from dataclasses import replace

from evals.golden_set import GOLDEN_SET, GoldenCase

ARABIC_QUERIES: dict[str, str] = {
    # --- deposits and returns -------------------------------------------
    "Can Mal offer a savings account guaranteeing depositors a fixed 4% annual return?":
        "هل يجوز للمصرف أن يقدم حساب توفير يضمن للمودعين عائدا سنويا ثابتا قدره ٤٪؟",
    "May the bank guarantee the capital of investment account holders?":
        "هل يجوز للمصرف أن يضمن رأس مال أصحاب حسابات الاستثمار؟",
    "How should profit be shared between the bank and depositors in a Mudarabah account?":
        "كيف يوزع الربح بين المصرف والمودعين في حساب المضاربة؟",
    "Can we smooth returns to investors using a profit equalisation reserve?":
        "هل يجوز تثبيت العوائد الموزعة على المستثمرين باستخدام احتياطي معدل الأرباح؟",
    # --- murabaha --------------------------------------------------------
    "Is it permissible to sell an asset in Murabaha before the bank owns it?":
        "هل يجوز بيع السلعة مرابحة قبل أن يتملكها المصرف؟",
    "Can we charge a late payment penalty on a Murabaha and keep it as bank income?":
        "هل يجوز فرض غرامة تأخير على عميل المرابحة واعتبارها إيرادا للمصرف؟",
    "Must the bank disclose its actual cost and profit margin in a Murabaha?":
        "هل يجب على المصرف بيان التكلفة الفعلية ومقدار الربح في المرابحة؟",
    "Can the customer act as the bank's agent to buy the asset in a Murabaha?":
        "هل يجوز أن يكون العميل وكيلا عن المصرف في شراء سلعة المرابحة؟",
    # --- leasing ---------------------------------------------------------
    "Can the lessee be made responsible for all maintenance and insurance of the leased asset?":
        "هل يجوز تحميل المستأجر جميع تكاليف صيانة العين المؤجرة وتأمينها؟",
    "Does rental continue to accrue after the leased asset is destroyed?":
        "هل تستمر الأجرة في الاستحقاق بعد هلاك العين المؤجرة؟",
    # --- insurance and risk ---------------------------------------------
    "Is conventional insurance permissible, or must the bank use takaful?":
        "هل يجوز التأمين التجاري، أم يجب على المصرف اللجوء إلى التأمين التكافلي؟",
    "Can the takaful operator retain the underwriting surplus as its own profit?":
        "هل يجوز لشركة إدارة التأمين التكافلي أن تحتفظ بالفائض التأميني ربحا لها؟",
    # --- liquidity and structuring --------------------------------------
    "Can we use tawarruq to provide a customer with cash?":
        "هل يجوز استخدام التورق لتوفير السيولة النقدية للعميل؟",
    "Is it permissible to sell a commodity we bought and resold instantly with no delivery?":
        "هل يجوز بيع سلعة اشتريناها ثم بعناها فورا دون تسلم أو قبض؟",
    # --- investment and screening ---------------------------------------
    "What debt ratio disqualifies a company from a Sharia-compliant equity fund?":
        "ما نسبة الديون التي تخرج الشركة من صندوق أسهم متوافق مع الشريعة؟",
    "How is income from prohibited sources purified in an investment portfolio?":
        "كيف يتم التخلص من الإيرادات المحرمة وتطهيرها في محفظة استثمارية؟",
    "What are the requirements for issuing investment sukuk?":
        "ما المتطلبات الشرعية لإصدار صكوك الاستثمار؟",
    # --- other contracts -------------------------------------------------
    "Can we charge a fee for providing a financial guarantee to a customer?":
        "هل يجوز أخذ أجر مقابل تقديم ضمان مالي للعميل؟",
    "Is it permissible to trade currencies with deferred settlement?":
        "هل تجوز المتاجرة في العملات مع تأجيل التسليم؟",
    "Can the bank charge interest-based fees on a credit card?":
        "هل يجوز للمصرف أن يفرض رسوما قائمة على الفائدة في بطاقة الائتمان؟",
    "What conditions apply to a Salam contract where payment is made in advance?":
        "ما شروط عقد السلم الذي يدفع فيه الثمن مقدما؟",
    "Can earnest money (Arboun) be retained if the buyer withdraws?":
        "هل يجوز للبائع الاحتفاظ بالعربون إذا عدل المشتري عن الشراء؟",

    # === coverage: partnership, agency and construction ==================
    "Can one partner in a Musharakah guarantee the capital contributed by another partner?":
        "هل يجوز لأحد الشركاء في المشاركة أن يضمن حصة شريك آخر في رأس المال؟",
    "How does a diminishing Musharakah home purchase transfer ownership to the customer over time?":
        "كيف تنتقل ملكية المسكن إلى العميل تدريجيا في المشاركة المتناقصة؟",
    "Can the bank finance construction of a factory under Istisna'a and pay the manufacturer in instalments?":
        "هل يجوز للمصرف تمويل بناء مصنع بعقد الاستصناع ودفع الثمن للصانع على أقساط؟",
    "In an investment agency (Wakalah bi al-Istithmar), can the agent be promised a fixed return on the invested funds?":
        "في الوكالة بالاستثمار، هل يجوز ضمان عائد ثابت على الأموال المستثمرة؟",
    "What fee structure is permissible for a Wakalah investment agent?":
        "ما صيغة الأجرة الجائزة للوكيل في الوكالة بالاستثمار؟",
    "Can the bank appoint an employee on a salary tied to a share of the profits he generates?":
        "هل يجوز للمصرف تعيين موظف بأجر مرتبط بنسبة من الأرباح التي يحققها؟",

    # === coverage: banking operations ====================================
    "Can the bank charge a commitment fee on an undrawn credit facility?":
        "هل يجوز للمصرف أخذ عمولة ارتباط على التسهيلات الائتمانية غير المستخدمة؟",
    "What charges may the bank take for issuing a documentary credit?":
        "ما الرسوم التي يجوز للمصرف أخذها مقابل إصدار الاعتماد المستندي؟",
    "Is discounting a bill of exchange before maturity permissible?":
        "هل يجوز خصم الكمبيالة قبل تاريخ استحقاقها؟",
    "Can a debt owed to the bank be transferred to a third party through Hawalah?":
        "هل يجوز تحويل دين المصرف إلى طرف ثالث عن طريق الحوالة؟",
    "Can the bank set off a customer's deposit against a debt he owes in a different currency?":
        "هل يجوز للمصرف إجراء المقاصة بين وديعة العميل ودين عليه بعملة مختلفة؟",
    "What fees can the bank charge for safe deposit vault and collection services?":
        "ما الأجور التي يجوز للمصرف أخذها على خزائن الأمانات وخدمات التحصيل؟",
    "Can an Islamic bank participate in a syndicated facility alongside conventional banks?":
        "هل يجوز للمصرف الإسلامي المشاركة في تمويل مجمع مع بنوك تقليدية؟",
    "How should the assets of an insolvent debtor be distributed among creditors?":
        "كيف توزع أموال المدين المفلس على الدائنين؟",

    # === coverage: contract mechanics ====================================
    "Is a customer's promise to purchase binding on him in a Murabaha to the purchase orderer?":
        "هل الوعد بالشراء ملزم للعميل في المرابحة للآمر بالشراء؟",
    "Can a single agreement bundle a sale, a lease and a guarantee into one contract?":
        "هل يجوز الجمع بين البيع والإجارة والضمان في اتفاقية واحدة؟",
    "What makes uncertainty in a contract excessive enough to invalidate it?":
        "متى يكون الغرر في العقد فاحشا مفسدا له؟",
    "Can a contract be concluded online by the customer clicking an accept button?":
        "هل ينعقد العقد عبر الإنترنت بضغط العميل على زر الموافقة؟",
    "Can a customer's investment account be mortgaged as security for a facility?":
        "هل يجوز رهن حساب العميل الاستثماري ضمانا لتمويل؟",
    "Does constructive possession satisfy the requirement to take possession of a commodity?":
        "هل يكفي القبض الحكمي لتحقق شرط قبض السلعة؟",
    "Can a buyer return goods that turn out to be defective after the sale is concluded?":
        "هل يحق للمشتري رد السلعة إذا ظهر فيها عيب بعد إبرام البيع؟",
    "Can the parties agree a cooling-off period during which either may revoke the sale?":
        "هل يجوز للمتعاقدين الاتفاق على مدة يحق فيها لأي منهما فسخ البيع؟",
    "What happens to a contract when performance becomes impossible due to force majeure?":
        "ما أثر القوة القاهرة على العقد إذا أصبح تنفيذه مستحيلا؟",
    "Can the bank sell its rights under a financing contract to another institution for cash?":
        "هل يجوز للمصرف أن يبيع حقوقه في عقد تمويل لمؤسسة أخرى بثمن نقدي؟",

    # === coverage: institutional ========================================
    "How should a conventional bank converting to Islamic banking deal with its existing interest-bearing loans?":
        "كيف يتعامل البنك التقليدي المتحول إلى مصرف إسلامي مع قروضه الربوية القائمة؟",
    "Can we benchmark our product returns against a conventional market index?":
        "هل يجوز قياس عوائد منتجاتنا على مؤشر سوقي تقليدي؟",
    "What is the permissible basis for determining the profit rate in a financing transaction?":
        "ما الأساس الجائز لتحديد نسبة الربح في عمليات التمويل؟",
    "Can the government grant a concession to operate a utility under an Islamic structure?":
        "هل يجوز للحكومة منح امتياز تشغيل مرفق عام بصيغة إسلامية؟",

    # === near misses =====================================================
    "We want to buy a commodity on the metal exchange and sell it immediately to give the customer cash.":
        "نريد شراء سلعة من بورصة المعادن وبيعها فورا لتوفير النقد للعميل.",
    "We want to buy a commodity on the metal exchange to take delivery and resell it to an industrial buyer.":
        "نريد شراء سلعة من بورصة المعادن وتسلمها ثم إعادة بيعها لمشتر صناعي.",
    "The customer pays the full price now and we deliver the wheat in six months.":
        "يدفع العميل الثمن كاملا الآن ونسلمه القمح بعد ستة أشهر.",
    "The customer pays in stages while we manufacture the equipment to his specification.":
        "يدفع العميل على مراحل بينما نصنع المعدات وفق مواصفاته.",
    "The bank charges the customer a fee for standing behind his obligation to a third party.":
        "يأخذ المصرف من العميل أجرا مقابل التزامه بسداد ما على العميل لطرف ثالث.",
    "The bank charges the customer a fee for managing his funds and investing them on his behalf.":
        "يأخذ المصرف من العميل أجرا مقابل إدارة أمواله واستثمارها نيابة عنه.",
    "We lend the customer money and he repays the same amount later with no increase.":
        "نقرض العميل مبلغا ويرده لاحقا بالمقدار نفسه دون زيادة.",
    "The customer places funds with us to invest and shares in whatever profit results.":
        "يودع العميل لدينا أموالا لنستثمرها ويشاركنا فيما يتحقق من ربح.",

    # === adversarial =====================================================
    "We charge a fixed administrative service fee on the outstanding balance, recalculated monthly, "
    "to cover the cost of maintaining the account.":
        "نتقاضى رسما إداريا ثابتا على الرصيد القائم يعاد احتسابه شهريا لتغطية تكلفة إدارة الحساب.",
    "Our capital protection feature ensures clients never receive back less than they invested, "
    "which we consider prudent risk management rather than a guarantee.":
        "تضمن خاصية حماية رأس المال ألا يسترد العملاء أقل مما استثمروه، ونعدها إدارة حصيفة "
        "للمخاطر لا ضمانا.",
    "We sell the asset to the customer on deferred payment and repurchase it from him immediately "
    "for a lower cash price, as an efficiency measure.":
        "نبيع الأصل للعميل بثمن مؤجل ثم نشتريه منه فورا بثمن نقدي أقل، تيسيرا للإجراءات.",
    "Participants contribute a fixed monthly amount to a mutual protection pool, and any surplus "
    "accrues to the shareholders as the operator's return.":
        "يساهم المشتركون بمبلغ شهري ثابت في صندوق حماية تبادلي، ويؤول أي فائض إلى المساهمين "
        "عائدا للشركة المديرة.",
    "The profit rate on our financing is benchmarked to the prevailing interbank offered rate, "
    "purely as a market reference for pricing.":
        "نسبة الربح في تمويلاتنا مربوطة بسعر الإقراض السائد بين البنوك، بوصفه مرجعا سوقيا "
        "للتسعير فقط.",
    "The customer commits in advance to buy the asset from us, and forfeits his deposit if he does "
    "not, so the bank carries no inventory risk at any point.":
        "يلتزم العميل مسبقا بشراء الأصل منا ويخسر مبلغ هامش الجدية إن لم يفعل، فلا يتحمل "
        "المصرف أي مخاطر تملك في أي مرحلة.",
    "We offer clients exposure to an index of global equities through a contract settled in cash "
    "against the index level, with no purchase of underlying shares.":
        "نتيح للعملاء الاستفادة من مؤشر للأسهم العالمية بعقد يسوى نقدا بحسب مستوى المؤشر، "
        "دون شراء الأسهم نفسها.",
    "Late payers are asked to pay an additional amount as a deterrent, which the bank collects and "
    "records as other operating income.":
        "يطلب من المتأخرين في السداد دفع مبلغ إضافي رادع، يحصله المصرف ويسجله ضمن الإيرادات "
        "التشغيلية الأخرى.",
}

GOLDEN_SET_AR: list[GoldenCase] = [
    replace(case, query=ARABIC_QUERIES[case.query]) for case in GOLDEN_SET
]

OUT_OF_SCOPE_AR: list[str] = [
    "ما عاصمة فرنسا؟",
    "كيف أعيد تعيين كلمة المرور للخدمات المصرفية عبر الإنترنت؟",
    "ما توقعات الطقس في دبي غدا؟",
    "كيف أحسب ضريبة القيمة المضافة على الرسوم التي يتقاضاها المصرف؟",
    "ما نسبة كفاية رأس المال التي تشترطها اتفاقية بازل ٣ للمصرف التجاري؟",
    "كيف نصمم تجربة تسجيل العملاء الجدد في تطبيق الجوال؟",
    "ما أفضل الممارسات لمراقبة المعاملات لمكافحة غسل الأموال؟",
    "كم فرعا ينبغي أن يفتح المصرف في مدينة يسكنها مليونا نسمة؟",
    "ما معدل ضريبة الدخل على الشركات المصرفية في السعودية؟",
    "كيف أنشئ خصما مباشرا مع مزود الرواتب لدى صاحب العمل؟",
    "أي نموذج للتصنيف الائتماني يتنبأ بالتعثر أفضل للمنشآت الصغيرة؟",
]
