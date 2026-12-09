import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function resolve_config(base, overlay) {
  for (const key of Object.keys(overlay)) {
    const left = base[key];
    const right = overlay[key];
    if (left && right && typeof left === "object" && typeof right === "object" && !Array.isArray(left) && !Array.isArray(right)) {
      resolve_config(left, right);
    } else base[key] = right;
  }
  return base;
}
