import type { ContentLang } from "@/api/types";

/**
 * Sample proposals, in the UI's language. Both editions of the standards are
 * indexed, and a question is answered from the edition in its own language, so
 * an Arabic example is searched against the Arabic text.
 */
export const EXAMPLES: readonly { key: string; query: Record<ContentLang, string> }[] = [
  {
    key: "murabahaPenalty",
    query: {
      en: "We offer Murabaha car financing. If the customer pays an instalment late, we charge a 2% monthly late fee and recognise it as bank income. Is this permissible?",
      ar: "نقدم تمويل السيارات بالمرابحة. إذا تأخر العميل في سداد قسط، نفرض غرامة تأخير شهرية قدرها ٢٪ ونعترف بها إيرادا للمصرف. هل هذا جائز؟",
    },
  },
  {
    key: "savingsReturn",
    query: {
      en: "We want to launch a savings account that guarantees customers a fixed 4% annual return on their deposits, regardless of how the bank's investments perform.",
      ar: "نريد إطلاق حساب توفير يضمن للعملاء عائدا سنويا ثابتا قدره ٤٪ على ودائعهم، بصرف النظر عن أداء استثمارات المصرف.",
    },
  },
  {
    key: "murabahaOwnership",
    query: {
      en: "Can the bank sign the Murabaha sale contract with the customer before it has purchased and taken possession of the asset from the supplier?",
      ar: "هل يجوز للمصرف توقيع عقد بيع المرابحة مع العميل قبل أن يشتري الأصل من المورد ويقبضه؟",
    },
  },
  {
    key: "ijarahMaintenance",
    query: {
      en: "In our Ijarah home lease, the customer (lessee) is responsible for all major structural maintenance and insurance of the property for the full lease term.",
      ar: "في عقد إجارة المسكن لدينا، يتحمل العميل (المستأجر) جميع أعمال الصيانة الأساسية للعقار وتأمينه طوال مدة الإجارة.",
    },
  },
  {
    key: "mudarabahLoss",
    query: {
      en: "In a Mudarabah investment fund, the fund manager contractually guarantees investors' capital against any loss. Is this structure acceptable?",
      ar: "في صندوق استثمار بالمضاربة، يضمن مدير الصندوق تعاقديا رأس مال المستثمرين من أي خسارة. هل هذا الهيكل مقبول؟",
    },
  },
  {
    key: "salamWheat",
    query: {
      en: "We pay a farmer the full price today for 100 tonnes of wheat of a specified grade, to be delivered in six months at an agreed location.",
      ar: "ندفع لمزارع اليوم الثمن كاملا مقابل ١٠٠ طن من القمح بدرجة محددة، تسلم بعد ستة أشهر في مكان متفق عليه.",
    },
  },
];

export type ExampleKey = (typeof EXAMPLES)[number]["key"];

/** The UI language as a content language: Arabic, or English for anything else. */
export function uiContentLang(uiLanguage: string): ContentLang {
  return uiLanguage.startsWith("ar") ? "ar" : "en";
}
