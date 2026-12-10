import type { UploadRules } from "@/lib/types";

export function extensionOf(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot === -1 ? "" : name.slice(dot).toLowerCase();
}

export function validateUpload(file: File, rules: UploadRules): string | null {
  if (!rules.extensions.includes(extensionOf(file.name))) {
    return `Choose a ${rules.extensions.join(" or ")} file straight from the camera.`;
  }
  if (file.size > rules.max_mb * 1024 * 1024) {
    return `This file is larger than the ${rules.max_mb} MB limit.`;
  }
  if (file.size === 0) {
    return "This file is empty.";
  }
  return null;
}
