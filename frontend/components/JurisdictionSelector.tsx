export default function JurisdictionSelector({
  jurisdictions,
  selected,
  onChange,
}: {
  jurisdictions: any[];
  selected: string;
  onChange: (id: string) => void;
}) {
  return (
    <select
      value={selected}
      onChange={(e) => onChange(e.target.value)}
      className="w-full px-3 py-2 bg-surface-1 border border-hairline rounded-md text-ink text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary transition-all appearance-none cursor-pointer"
    >
      <option value="" className="bg-surface-1">
        Select your jurisdiction...
      </option>
      {jurisdictions.map((j) => (
        <option key={j.id} value={j.id} className="bg-surface-1">
          {j.label}
        </option>
      ))}
    </select>
  );
}
