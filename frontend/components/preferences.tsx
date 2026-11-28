"use client";

import { useEffect, useState } from "react";

export function Preferences() {
  const [choice, setChoice] = useState("system");
  useEffect(() => {
    try { setChoice(localStorage.getItem("lecturelens-theme") || "system"); } catch {}
  }, []);
  function choose(value: string) {
    setChoice(value);
    document.documentElement.dataset.theme = value;
    try { localStorage.setItem("lecturelens-theme", value); } catch {}
  }
  return <fieldset className="panel theme-picker"><legend>Appearance</legend>
    <p>Choose how LectureLens looks on this device.</p>
    <div>{["system", "light", "dark"].map(item => <label key={item}>
      <input type="radio" name="theme" checked={choice === item} onChange={() => choose(item)}/>
      {item === "system" ? "Use device setting" : item === "light" ? "Light" : "Dark"}</label>)}</div></fieldset>;
}
