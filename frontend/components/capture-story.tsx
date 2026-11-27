"use client";

import { useEffect, useRef, useState } from "react";

const steps = [
  ["Capture", "Record with your microphone, or bring an audio or video file from your device."],
  ["Prepare", "LectureLens extracts the audio and converts it to a single 16 kHz channel on your laptop."],
  ["Split", "Long recordings become ten-minute chunks with a five-second overlap by default, preserving the sound on either side of a cut."],
];

export function CaptureStory() {
  const section = useRef<HTMLElement>(null);
  const [active, setActive] = useState(0);
  useEffect(() => {
    const rows = section.current?.querySelectorAll("article");
    if (!rows) return;
    let frame = 0;
    function update() {
      frame = 0;
      const line = window.innerHeight * .57;
      let closest = 0;
      rows?.forEach((row, i) => { if (row.getBoundingClientRect().top <= line) closest = i; });
      setActive(closest);
    }
    function queue() { if (!frame) frame = requestAnimationFrame(update); }
    update();
    window.addEventListener("scroll", queue, { passive: true }); window.addEventListener("resize", queue);
    return () => { cancelAnimationFrame(frame); window.removeEventListener("scroll", queue); window.removeEventListener("resize", queue); };
  }, []);
  return <section ref={section} className="story" aria-labelledby="story-heading">
    <div className="story-visual" data-step={active}>
      <h2 id="story-heading">From room to waveform.</h2>
      <div className="track-art" aria-hidden="true">
        {Array.from({length: 60}, (_, i) => {
          const envelope = .2 + .8 * Math.abs(Math.sin(i * .14) * Math.cos(i * .23));
          return <i key={i} style={{height: `${12 + 85 * envelope * Math.abs(Math.cos(i * .96))}%`}}/>;
        })}
      </div>
    </div>
    <div className="chapters">{steps.map(([name, detail], i) =>
      <article key={name} data-current={active === i}><h3>{name}</h3><p>{detail}</p></article>)}</div>
  </section>;
}
