type Variant = "error" | "info" | "success";

const styles: Record<Variant, string> = {
  error: "border-red-200 bg-red-50 text-red-800",
  info: "border-brand-200 bg-brand-50 text-brand-900",
  success: "border-emerald-200 bg-emerald-50 text-emerald-800",
};

export function Alert({ variant = "info", children }: { variant?: Variant; children: React.ReactNode }) {
  return <div className={`rounded-lg border px-4 py-3 text-sm ${styles[variant]}`}>{children}</div>;
}
