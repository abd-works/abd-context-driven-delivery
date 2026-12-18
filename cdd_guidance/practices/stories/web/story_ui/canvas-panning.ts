// How the Story UI's canvas pans, kept by hand in its presentation of Stories nodes: a right-drag moves the map under
// the pointer, even when the pointer leaves the canvas, until the button is let go. Layout only; nothing of a node.
import type React from 'react';
import { useCallback, useEffect, useRef, useState } from 'react';

const RIGHT_MOUSE_BUTTON = 2;
type PanStart = { x: number; y: number; left: number; top: number };

// While a pan is under way the canvas follows the pointer, even when the pointer leaves it, until the button is let go.
function usePanFollowingPointer(canvasRef: React.RefObject<HTMLDivElement>, panStart: PanStart | null, stopPanning: () => void) {
  useEffect(() => {
    if (!panStart) return undefined;
    const move = (pointer: MouseEvent) => {
      if (!canvasRef.current) return;
      canvasRef.current.scrollLeft = panStart.left - (pointer.clientX - panStart.x);
      canvasRef.current.scrollTop = panStart.top - (pointer.clientY - panStart.y);
    };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', stopPanning);
    return () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', stopPanning);
    };
  }, [canvasRef, panStart, stopPanning]);
}

// Right-drag pans the canvas, even when the pointer leaves it: the canvas takes canvasRef, onMouseDown and
// onContextMenu, and shows the grabbing pointer while isPanning.
export function useCanvasPanning() {
  const canvasRef = useRef<HTMLDivElement>(null);
  const [panStart, setPanStart] = useState<PanStart | null>(null);
  const stopPanning = useCallback(() => setPanStart(null), []);
  usePanFollowingPointer(canvasRef, panStart, stopPanning);

  const onMouseDown = (press: React.MouseEvent<HTMLDivElement>) => {
    if (press.button !== RIGHT_MOUSE_BUTTON) return;
    press.preventDefault();
    setPanStart({ x: press.clientX, y: press.clientY, left: canvasRef.current?.scrollLeft ?? 0, top: canvasRef.current?.scrollTop ?? 0 });
  };
  return { canvasRef, isPanning: panStart !== null, onMouseDown, onContextMenu: (press: React.MouseEvent) => press.preventDefault() };
}

export type CanvasPanning = ReturnType<typeof useCanvasPanning>;
