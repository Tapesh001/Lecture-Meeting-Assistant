import { Preferences } from "@/components/preferences";

export default function Settings() {
  return <main className="shell settings-page"><nav><a href="/">LectureLens</a> / <a href="/library">My library</a></nav>
    <h1>Settings</h1><Preferences/><a className="footer-link" href="/usage">View account usage →</a></main>;
}
