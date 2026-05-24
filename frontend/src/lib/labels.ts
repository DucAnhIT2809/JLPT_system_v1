export const WF_LABELS = ["prefix", "suffix", "compound_verb"] as const;

export type WfLabel = (typeof WF_LABELS)[number];

export const LABEL_NAMES: Record<string, string> = {
  prefix: "Tiền tố",
  suffix: "Hậu tố",
  compound_verb: "Động từ ghép",
};

export function labelName(label: string): string {
  return LABEL_NAMES[label] ?? label;
}

export function defaultChartStats(): { label: string; error_rate: number }[] {
  return WF_LABELS.map((label) => ({ label, error_rate: 0 }));
}

export function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("vi-VN", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function sessionTypeName(type: string): string {
  if (type === "diagnostic") return "Chẩn đoán";
  if (type === "practice") return "Luyện tập";
  return type;
}
