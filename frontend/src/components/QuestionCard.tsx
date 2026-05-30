type Props = {
  questionText: string;
  choices: string[];
  disabled?: boolean;
  onSelect: (index: number) => void;
};

export function QuestionCard({ questionText, choices, disabled, onSelect }: Props) {
  return (
    <div className="card">
      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-brand-600">Câu hỏi</p>
      <h3 className="mb-6 mt-0 text-lg font-semibold leading-relaxed text-slate-900 md:text-xl">{questionText}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        {choices.map((c, idx) => (
          <button
            type="button"
            key={`${c}-${idx}`}
            disabled={disabled}
            className="group flex items-start gap-3 rounded-lg border border-slate-200 bg-slate-50/50 px-4 py-3.5 text-left transition hover:border-brand-300 hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-60"
            onClick={() => onSelect(idx)}
          >
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-white text-sm font-bold text-brand-700 shadow-sm ring-1 ring-slate-200 group-hover:ring-brand-200">
              {idx + 1}
            </span>
            <span className="pt-0.5 font-medium text-slate-800">{c}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
