"use client";

import { useEffect, useRef, useState, type RefObject } from "react";

type Player = {
  seekTo(seconds: number, allowSeekAhead: boolean): void;
  getCurrentTime(): number;
  getDuration(): number;
  getPlayerState(): number;
  playVideo(): void;
  pauseVideo(): void;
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
  const embedded = useRef<Player | null>(null);
  const [audioOnly, setAudioOnly] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (![" ", "ArrowLeft", "ArrowRight"].includes(event.key) || event.defaultPrevented ||
          event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      if (event.target instanceof Element && event.target.closest(
        'input,textarea,select,button,a,summary,[contenteditable]:not([contenteditable=false]),audio,video,[role=tab]')) return;
      const media = native.current;
      const player = embedded.current;
      if (!media && !player) return;
      event.preventDefault();
      if (event.key === " ") {
        if (event.repeat) return;
        if (media) {
          if (media.paused) void media.play().catch(() => setError("Use the playback controls to start the recording."));
          else media.pause();
        } else if (player?.getPlayerState() === 1) player.pauseVideo();
        else player?.playVideo();
      } else {
        const now = media?.currentTime ?? player?.getCurrentTime() ?? 0;
        const duration = media?.duration ?? player?.getDuration() ?? 0;
        if (Number.isFinite(duration) && duration > 0)
          seek.current?.(Math.max(0, Math.min(duration, now + (event.key === "ArrowRight" ? 5 : -5))));
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [seek]);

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
            embedded.current = player;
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
    return () => { disposed = true; embedded.current = null; clearInterval(timer); seek.current = null; player?.destroy(); };
  }, [youtube, seek, onTime, onDuration]);

  const hint = <small className="player-hint">Space to play or pause · ← / → to skip 5 seconds</small>;
  if (youtube) return <>{hint}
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
  return <>{hint}
    {video && !audioOnly
      ? <video {...shared} className="transcript-video" playsInline src={base + "/media?video=true"}
          onLoadedMetadata={event => { if (!event.currentTarget.videoWidth) setAudioOnly(true); }}
          onError={() => { setAudioOnly(true); setError("Playing the prepared audio track for this video."); }}/>
      : <audio {...shared} src={base + "/media"} onError={() => setError("The audio could not be loaded.")}/>}
    {error && <p role="status">{error}</p>}
  </>;
}
