type Option<T extends string> = { value: T; label: string; disabled?: boolean };

type SegmentedProps<T extends string> = {
  options: Option<T>[];
  value: T;
  onChange: (value: T) => void;
  label: string;
  stretch?: boolean;
};

export function Segmented<T extends string>({
  options,
  value,
  onChange,
  label,
  stretch = false,
}: SegmentedProps<T>) {
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={`inline-flex rounded-[7px] bg-sunken p-[3px] ${stretch ? "w-full" : ""}`}
    >
      {options.map((option) => {
        const selected = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={selected}
            disabled={option.disabled}
            onClick={() => onChange(option.value)}
            className={`h-8 rounded-[5px] px-3 text-[13px] font-medium transition-colors disabled:cursor-not-allowed disabled:text-ink-mute/60 ${
              stretch ? "flex-1" : ""
            } ${
              selected
                ? "bg-surface text-ink shadow-[0_0_0_1px_var(--color-line),0_1px_2px_rgba(29,28,26,0.06)]"
                : "text-ink-soft hover:text-ink"
            }`}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}
