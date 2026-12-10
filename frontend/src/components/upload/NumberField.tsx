type NumberFieldProps = {
  id: string;
  label: string;
  unit: string;
  value: string;
  step: number;
  invalid: boolean;
  onChange: (value: string) => void;
};

export function NumberField({ id, label, unit, value, step, invalid, onChange }: NumberFieldProps) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-[12.5px] text-ink-soft">
        {label}
      </label>
      <div
        className={`flex h-9 items-center rounded-md border bg-surface transition-colors focus-within:border-ink ${
          invalid ? "border-major" : "border-line-strong"
        }`}
      >
        <input
          id={id}
          type="number"
          inputMode="decimal"
          min={0}
          step={step}
          value={value}
          aria-invalid={invalid}
          onChange={(event) => onChange(event.target.value)}
          className="h-full w-full min-w-0 bg-transparent px-3 font-mono text-[13px] tabular-nums outline-none focus-visible:outline-none"
        />
        {unit && <span className="shrink-0 pr-3 text-[12px] text-ink-mute">{unit}</span>}
      </div>
    </div>
  );
}
