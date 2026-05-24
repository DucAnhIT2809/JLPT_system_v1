import type { ReactNode } from "react";
import { Link } from "react-router-dom";

type Props = {
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
  icon?: ReactNode;
};

export function EmptyState({ title, description, actionLabel, actionTo, icon }: Props) {
  return (
    <div className="flex flex-col items-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/80 px-6 py-12 text-center">
      {icon ? <div className="mb-4 text-4xl">{icon}</div> : null}
      <h3 className="text-lg font-semibold text-slate-800">{title}</h3>
      <p className="mt-2 max-w-md text-sm text-slate-600">{description}</p>
      {actionLabel && actionTo ? (
        <Link className="btn-primary mt-6" to={actionTo}>
          {actionLabel}
        </Link>
      ) : null}
    </div>
  );
}
