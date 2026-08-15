import type { Gift } from "@/lib/types";

/**
 * Reproduces the real Telegram gift backdrop:
 *   radial gradient (center -> edge) + the gift's symbol tiled as a subtle
 *   pattern in the symbol color (two offset layers = the diamond lattice).
 * Renders behind its children (the model sticker).
 */
export function GiftBackdrop({
  gift,
  cell = 24,
  className = "",
  children,
}: {
  gift: Gift;
  cell?: number;
  className?: string;
  children?: React.ReactNode;
}) {
  const center = gift.backdrop_center_color || "#1a1c2b";
  const edge = gift.backdrop_edge_color || "#0e0f17";
  const symbolColor = gift.backdrop_symbol_color || "#ffffff";
  // Proxy the symbol through our own origin — the CDN lacks CORS headers, which
  // browsers require for CSS mask-image (unlike plain <img>).
  const sym = gift.symbol_image_url ? `/api/symbol/${gift.gift_id}` : "";

  const layer = (offset: boolean): React.CSSProperties => ({
    position: "absolute",
    inset: 0,
    backgroundColor: symbolColor,
    WebkitMaskImage: `url(${sym})`,
    maskImage: `url(${sym})`,
    WebkitMaskRepeat: "repeat",
    maskRepeat: "repeat",
    WebkitMaskSize: `${cell}px`,
    maskSize: `${cell}px`,
    WebkitMaskPosition: offset ? `${cell / 2}px ${cell / 2}px` : "0 0",
    maskPosition: offset ? `${cell / 2}px ${cell / 2}px` : "0 0",
    opacity: 0.2,
    pointerEvents: "none",
  });

  return (
    <div
      className={`relative overflow-hidden ${className}`}
      style={{ background: `radial-gradient(circle at 50% 42%, ${center} 0%, ${edge} 100%)` }}
    >
      {sym && (
        <>
          <div aria-hidden style={layer(false)} />
          <div aria-hidden style={layer(true)} />
        </>
      )}
      <div className="relative h-full w-full">{children}</div>
    </div>
  );
}
