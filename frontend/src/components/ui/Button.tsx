import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "quiet";
type Size = "sm" | "md";

const variants: Record<Variant, string> = {
  primary: "bg-ink text-surface hover:bg-ink/85 disabled:bg-ink/35",
  secondary:
    "border border-line-strong bg-surface text-ink hover:border-ink-mute disabled:text-ink-mute disabled:hover:border-line-strong",
  quiet: "text-ink-soft hover:bg-sunken hover:text-ink disabled:text-ink-mute",
};

const sizes: Record<Size, string> = {
  sm: "h-8 gap-1.5 px-3 text-[13px]",
  md: "h-9 gap-2 px-3.5 text-[13.5px]",
};

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: Size;
};

export function Button({
  variant = "secondary",
  size = "md",
  className = "",
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex shrink-0 items-center justify-center rounded-md font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    />
  );
}
