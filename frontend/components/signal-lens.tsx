"use client";

import { useEffect, useRef, useState } from "react";
import { Pause, Play } from "lucide-react";

export function SignalLens() {
  const surface = useRef<HTMLCanvasElement>(null);
  const lastPhase = useRef(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const canvas = surface.current;
    const pen = canvas?.getContext("2d");
    if (!canvas || !pen) return;
    const element = canvas;
    const ctx = pen;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let visible = true, frame = 0, previous = 0, phase = lastPhase.current;
    let tilt = 0, target = 0;
    function draw(now: number) {
      frame = 0;
      const width = element.clientWidth, height = element.clientHeight;
      if (!width || !height) return;
      const ratio = Math.min(devicePixelRatio, 2);
      if (element.width !== Math.round(width * ratio) || element.height !== Math.round(height * ratio)) {
        element.width = Math.round(width * ratio);
        element.height = Math.round(height * ratio);
      }
      const moving = visible && !document.hidden && !motion.matches && !paused;
      if (moving && previous) phase += Math.min(now - previous, 60) * .00028;
      previous = now;
      tilt += ((moving ? target : 0) - tilt) * .07;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const radius = Math.min(width * .43, height * .41);
      const angle = -.82 + .12 * Math.sin(phase) + tilt;
      // Project a stack of rippled rings to give the signal a hollow, rotating core.
      for (let ring = 0; ring < 76; ring++) {
        const t = ring / 75, v = t * Math.PI * 2;
        ctx.beginPath();
        for (let i = 0; i <= 150; i++) {
          const u = i / 150 * Math.PI * 2;
          const ripple = .065 * Math.sin(4 * u + phase * 2 + v) + .035 * Math.cos(7 * u - phase);
          const r = .70 + .22 * Math.cos(v) + ripple;
          const x = r * Math.cos(u), y = r * Math.sin(u);
          const z = .28 * Math.sin(v) + .16 * Math.sin(3 * u + phase);
          const a = x * Math.cos(angle) + z * Math.sin(angle);
          const depth = z * Math.cos(angle) - x * Math.sin(angle);
          const scale = radius / (1 - depth * .14);
          const px = width / 2 + scale * (a * .91 - y * .40);
          const py = height / 2 + scale * (a * .40 + y * .91);
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = `hsla(${185 + 86 * t}, 95%, ${62 + 17 * Math.sin(t * Math.PI)}%, .58)`;
        ctx.lineWidth = 1.15;
        ctx.stroke();
      }
      if (moving) frame = requestAnimationFrame(draw);
    }
    function refresh() {
      cancelAnimationFrame(frame);
      previous = 0;
      frame = requestAnimationFrame(draw);
    }
    function point(e: PointerEvent) {
      const rect = element.getBoundingClientRect();
      target = ((e.clientX - rect.left) / rect.width - .5) * .45;
    }
    function reset() { target = 0; }
    const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; refresh(); });
    const resize = new ResizeObserver(refresh);
    observer.observe(element); resize.observe(element);
    motion.addEventListener("change", refresh);
    document.addEventListener("visibilitychange", refresh);
    element.addEventListener("pointermove", point);
    element.addEventListener("pointerleave", reset);
    refresh();
    return () => {
      lastPhase.current = phase;
      cancelAnimationFrame(frame); observer.disconnect(); resize.disconnect();
      motion.removeEventListener("change", refresh);
      document.removeEventListener("visibilitychange", refresh);
      element.removeEventListener("pointermove", point);
      element.removeEventListener("pointerleave", reset);
    };
  }, [paused]);

  return <div className="lens-scene">
    <canvas ref={surface} aria-hidden="true"/>
    <button type="button" className="motion-toggle" aria-label={paused ? "Play signal animation" : "Pause signal animation"}
      onClick={() => setPaused(p => !p)}>{paused ? <Play size={16}/> : <Pause size={16}/>}</button>
  </div>;
}
