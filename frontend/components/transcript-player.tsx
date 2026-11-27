"use client";

import { useEffect, useRef, useState, type RefObject } from "react";

type Player = {
  seekTo(seconds: number, allowSeekAhead: boolean): void;
  getCurrentTime(): number;
  getDuration(): number;
  destroy(): void;
};
type YouTube = { Player: new (node: HTMLElement, options: {
  videoId: string; playerVars: { origin: string; playsinline: number };
  events: { onReady(): void; onError(): void };
}) => Player };
declare global {
  interface Window { YT?: YouTube; onYouTubeIframeAPIReady?: () => void }
}
let loading: Promise<YouTube> | undefined;

function youtubeAPI() {
  if (window.YT?.Player) return Promise.resolve(window.YT);
  if (!loading) loading = new Promise<YouTube>((resolve, reject) => {
    const script = document.createElement("script");
    const previous = window.onYouTubeIframeAPIReady;
    const timeout = window.setTimeout(failed, 15000);
    function failed() {
      clearTimeout(timeout);
      window.onYouTubeIframeAPIReady = previous;
      script.remove(); loading = undefined;
      reject(new Error("YouTube unavailable"));
    }
    window.onYouTubeIframeAPIReady = () => {
      clearTimeout(timeout);
      window.onYouTubeIframeAPIReady = previous;
      previous?.();
      resolve(window.YT!);
    };
    script.onerror = failed;
    script.src = "https://www.youtube.com/iframe_api";
    document.head.appendChild(script);
  });
  return loading;
}

type Props = {
  base: string; youtube: string | null; video: boolean;
  seek: RefObject<((seconds: number) => void) | null>;
  onTime: (seconds: number) => void; onDuration: (seconds: number) => void;
};

export function TranscriptPlayer({ base, youtube, video, seek, onTime, onDuration }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const native = useRef<HTMLMediaElement | null>(null);
  const [audioOnly, setAudioOnly] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!youtube || !host.current) {
      seek.current = seconds => { if (native.current) native.current.currentTime = seconds; };
      return () => { seek.current = null; };
    }
    let disposed = false;
    let player: Player | undefined;
    let timer: number | undefined;
    const container = host.current;
    const failed = () => { if (!disposed) setError("YouTube playback is unavailable here. Open the source to watch it."); };
    youtubeAPI().then(api => {
      if (disposed) return;
      const target = document.createElement("div");
      container.replaceChildren(target);
      player = new api.Player(target, {
        videoId: new URL(youtube).searchParams.get("v")!, playerVars: { origin: location.origin, playsinline: 1 },
        events: {
          onReady() {
            if (disposed || !player) return;
            seek.current = seconds => player?.seekTo(seconds, true);
            const tick = () => {
              const now = player?.getCurrentTime();
              if (Number.isFinite(now)) onTime(now!);
              const duration = player?.getDuration();
              if (duration && Number.isFinite(duration)) onDuration(duration);
            };
            tick(); timer = window.setInterval(tick, 250);
          },
          onError: failed,
        },
      });
    }).catch(failed);
    return () => { disposed = true; clearInterval(timer); seek.current = null; player?.destroy(); };
  }, [youtube, seek, onTime, onDuration]);

  if (youtube) return <>
    <div className="transcript-video embed" ref={host}/>
    {error && <p role="status">{error}</p>}
    <a className="source-link" target="_blank" rel="noreferrer" href={youtube}>Open source on YouTube ↗</a>
  </>;
  const shared = {
    controls: true, preload: "metadata", "aria-label": "Recording playback",
    ref: (element: HTMLMediaElement | null) => { native.current = element; },
    onTimeUpdate: () => onTime(native.current?.currentTime || 0),
    onSeeked: () => onTime(native.current?.currentTime || 0),
  };
  return <>
    {video && !audioOnly
      ? <video {...shared} className="transcript-video" playsInline src={base + "/media?video=true"}
          onLoadedMetadata={event => { if (!event.currentTarget.videoWidth) setAudioOnly(true); }}
          onError={() => { setAudioOnly(true); setError("Playing the prepared audio track for this video."); }}/>
      : <audio {...shared} src={base + "/media"} onError={() => setError("The audio could not be loaded.")}/>}
    {error && <p role="status">{error}</p>}
  </>;
}
