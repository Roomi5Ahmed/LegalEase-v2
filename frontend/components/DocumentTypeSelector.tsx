export default function DocumentTypeSelector({
  types,
  selected,
  onChange,
}: {
  types: any[];
  selected: string;
  onChange: (id: string) => void;
}) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {types.map((t) => (
        <button
          key={t.id}
          onClick={() => onChange(t.id)}
          className={`p-3 rounded-md border text-left transition-all ${
            selected === t.id
              ? "border-primary bg-surface-2"
              : "border-hairline bg-surface-1 hover:border-hairline-strong"
          }`}
        >
          <div className="text-ink text-sm font-medium">{t.label}</div>
          <div className="text-ink-subtle text-xs mt-0.5">{t.description}</div>
        </button>
      ))}
    </div>
  );
}
