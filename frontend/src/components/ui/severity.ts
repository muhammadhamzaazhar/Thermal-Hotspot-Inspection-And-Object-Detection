import type { Severity } from "@/lib/types";

type Tone = {
  bar: string;
  text: string;
  border: string;
  chip: string;
  tint: string;
  edge: string;
};

export const severityTone: Record<Severity, Tone> = {
  possible: {
    bar: "bg-possible",
    text: "text-possible",
    border: "border-possible-light",
    chip: "bg-possible-light text-stage",
    tint: "bg-possible-tint",
    edge: "border-possible-edge",
  },
  probable: {
    bar: "bg-probable",
    text: "text-probable",
    border: "border-probable-light",
    chip: "bg-probable-light text-stage",
    tint: "bg-probable-tint",
    edge: "border-probable-edge",
  },
  major: {
    bar: "bg-major",
    text: "text-major",
    border: "border-major-light",
    chip: "bg-major-light text-stage",
    tint: "bg-major-tint",
    edge: "border-major-edge",
  },
};

export const severityRank: Record<Severity, number> = { possible: 0, probable: 1, major: 2 };
