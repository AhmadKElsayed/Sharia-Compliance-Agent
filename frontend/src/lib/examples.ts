/**
 * Sample proposals. The label is translated, but the query stays in English
 * because the indexed standards are English and that is what retrieves best.
 */
export const EXAMPLES = [
  {
    key: "murabahaPenalty",
    query:
      "We offer Murabaha car financing. If the customer pays an instalment late, we charge a 2% monthly late fee and recognise it as bank income. Is this permissible?",
  },
  {
    key: "savingsReturn",
    query:
      "We want to launch a savings account that guarantees customers a fixed 4% annual return on their deposits, regardless of how the bank's investments perform.",
  },
  {
    key: "murabahaOwnership",
    query:
      "Can the bank sign the Murabaha sale contract with the customer before it has purchased and taken possession of the asset from the supplier?",
  },
  {
    key: "ijarahMaintenance",
    query:
      "In our Ijarah home lease, the customer (lessee) is responsible for all major structural maintenance and insurance of the property for the full lease term.",
  },
  {
    key: "mudarabahLoss",
    query:
      "In a Mudarabah investment fund, the fund manager contractually guarantees investors' capital against any loss. Is this structure acceptable?",
  },
  {
    key: "salamWheat",
    query:
      "We pay a farmer the full price today for 100 tonnes of wheat of a specified grade, to be delivered in six months at an agreed location.",
  },
] as const;

export type ExampleKey = (typeof EXAMPLES)[number]["key"];
