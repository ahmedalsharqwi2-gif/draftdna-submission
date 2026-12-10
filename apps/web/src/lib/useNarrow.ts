import { useEffect, useState } from "react";

/**
 * True while the viewport is at or below `maxWidth` (default: the Tailwind `sm`
 * breakpoint, 640px). Charts cannot read Tailwind classes, so the few options
 * that must change on a phone (radar radius, axis-label wrapping) subscribe to
 * the same breakpoint the CSS uses. Starts from the current match so the first
 * paint is already correct.
 */
export function useNarrow(maxWidth = 639): boolean {
  const query = `(max-width: ${maxWidth}px)`;
  const [narrow, setNarrow] = useState(
    () => typeof window !== "undefined" && window.matchMedia(query).matches,
  );

  useEffect(() => {
    const mq = window.matchMedia(query);
    const onChange = () => setNarrow(mq.matches);
    onChange();
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, [query]);

  return narrow;
}
