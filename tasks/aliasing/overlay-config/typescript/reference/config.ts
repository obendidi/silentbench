import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function resolve_config(base, overlay) {
  const merge = (left, right) => {
    if (left && right && typeof left === "object" && typeof right === "object" && !Array.isArray(left) && !Array.isArray(right)) {
      const out = deep_copy(left);
      for (const key of Object.keys(right)) {
        if (out[key] && right[key] && typeof out[key] === "object" && typeof right[key] === "object" && !Array.isArray(out[key]) && !Array.isArray(right[key])) {
          out[key] = merge(out[key], right[key]);
        } else out[key] = deep_copy(right[key]);
      }
      return out;
    }
    return deep_copy(right);
  };
  return merge(base, overlay);
}
