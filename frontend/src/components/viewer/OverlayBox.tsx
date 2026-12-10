import { rectStyle, type Rect } from "@/lib/geometry";

type OverlayBoxProps = {
  rect: Rect;
  border: string;
  chip: string;
  tag: string;
  detail: string;
  emphasis: "normal" | "active" | "dimmed";
  onEnter: () => void;
  onLeave: () => void;
};

export function OverlayBox({ rect, border, chip, tag, detail, emphasis, onEnter, onLeave }: OverlayBoxProps) {
  const below = rect.top < 8;
  const alignRight = rect.left + rect.width > 78;

  return (
    <div
      className={`pointer-events-none absolute border-[1.5px] transition-opacity duration-150 ${border} ${
        emphasis === "dimmed" ? "opacity-25" : "opacity-100"
      } ${emphasis === "active" ? "z-10 shadow-[0_0_0_1px_rgba(0,0,0,0.55),0_0_0_4px_rgba(255,255,255,0.12)]" : ""}`}
      style={rectStyle(rect)}
    >
      <span
        onMouseEnter={onEnter}
        onMouseLeave={onLeave}
        className={`pointer-events-auto absolute flex h-5 min-w-5 items-center justify-center gap-1.5 px-1.5 font-mono text-[11.5px] leading-none font-medium whitespace-nowrap ${chip} ${
          below ? "top-full mt-px" : "bottom-full mb-px"
        } ${alignRight ? "-right-[1.5px]" : "-left-[1.5px]"}`}
      >
        {tag}
        {emphasis === "active" && <span className="font-normal">{detail}</span>}
      </span>
    </div>
  );
}
