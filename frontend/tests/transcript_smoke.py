"""Run against the local Next.js site. Use a temporary real API and a fake speech provider."""
import io
import sys
import wave
from pathlib import Path
from unittest.mock import patch

from local_api import temporary_api, route_api
from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.ai.stt import Segment
from app.ai.chat import Answer, SupportedPoint
from app.ai.client import AIError
from app.ai.study import Deck, Exam, MindMap, Quiz
from app.ai.vision import SlideReading
from app.ai.notes import Action, GROUPS, Section

BASE = "http://127.0.0.1:3000"
LINES = [Segment(start_time=0, end_time=1, speaker="Speaker 1", text="Opening question"),
         Segment(start_time=2, end_time=4, speaker="Speaker 2", text="Mixed language answer")]


def recording():
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(16000 * 2 * 5))
    return data.getvalue()


def sample_notes(settings, kind, evidence, target=None):
    categories = [target["category"]] if target else GROUPS[kind]
    titles = {"formulas": "Velocity", "actions": "Follow-up"}
    sections = []
    for category in categories:
        points = ["Distance", "Time", "Velocity"] if category == "summary" else []
        if category == "formulas":
            points = ["Average velocity is $v=d/t$."]
        actions = [Action(task="Measure distance", owner="Asha", deadline="Friday")] if category == "actions" else []
        sections.append(Section(category=category, title="Revised" if target else titles.get(category, category),
                                line=2, points=points, actions=actions))
    return sections


def check_slides(page):
    page.get_by_role("button", name="Slides", exact=True).click()
    image = Image.new("RGB", (480, 270), "white")
    draw = ImageDraw.Draw(image)
    draw.text((25, 25), "Velocity", fill="black", font_size=32)
    draw.text((25, 110), "v = d / t", fill="navy", font_size=28)
    deck = io.BytesIO()
    image.save(deck, "PDF", save_all=True, append_images=[Image.new("RGB", (480, 270), "lightblue")])
    page.get_by_label("Slide files").set_input_files({"name": "Velocity.pdf", "mimeType": "application/pdf",
                                                       "buffer": deck.getvalue()})
    cards = page.locator(".slide-card")
    expect(cards).to_have_count(2, timeout=18000)
    first = cards.first
    expect(first.locator(".katex")).to_be_visible()
    first.locator("img").evaluate("img => img.decode()")
    assert first.locator("img").evaluate("img => img.naturalWidth > 0")
    first.get_by_label("Recording time (seconds)").fill("3")
    first.get_by_role("button", name="Save time").click()
    first.get_by_role("button", name="Jump to 00:03").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 3) < .1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Notes", exact=True).click()
    evidence = page.locator("article[data-category=topic] .note-slide")
    expect(evidence.get_by_role("button", name="Slide at 00:03")).to_be_visible()
    expect(evidence.get_by_text("Distance over time")).to_be_visible()


def sample_study(settings, tool, evidence, count, difficulty):
    if tool == "quiz":
        return Quiz(questions=[{"question": f"Which idea is discussed in example {i + 1}?",
                               "options": ["Velocity", "Area", "Volume", "Mass"], "answer": 0,
                               "explanation": "The example compares motion.", "line": 2} for i in range(count)])
    if tool == "flashcards":
        return Deck(cards=[{"front": "Define velocity.", "back": "Displacement per time."},
                           {"front": "Give the unit.", "back": "Metres per second."}])
    if tool == "exam":
        return Exam(questions=[{"marks": marks, "question": f"Explain motion for {marks} marks.",
                               "model_answer": "Use displacement divided by time."} for marks in (2, 5, 10)])
    return MindMap(title="Motion", topics=[{"title": "Velocity", "subtopics": [
        {"title": "Units", "details": ["Metres per second."]}]}])


def check_study(page):
    page.get_by_role("button", name="Study", exact=True).click()
    panel = page.get_by_role("region", name="Study tools")
    panel.get_by_role("combobox", name="Difficulty").select_option("medium")
    panel.get_by_role("button", name="Generate quiz").click()
    expect(panel.get_by_role("button", name="Next question")).to_be_disabled()
    language = page.get_by_label("Notes & study language")
    panel.get_by_role("radio").nth(1).check()
    language.select_option("hi")
    expect(panel.get_by_text("क्षेत्रफल", exact=True)).to_be_visible()
    expect(panel.get_by_role("radio").nth(1)).to_be_checked()
    for i in range(5):
        panel.get_by_role("radio").nth(1 if i == 0 else 0).check()
        panel.get_by_role("button", name="Finish quiz" if i == 4 else "Next question").click()
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    language.select_option("")
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    panel.get_by_role("button", name="Review at 00:02").first.click()
    expect(page.locator("li[aria-current=time]")).to_be_visible()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    page.get_by_role("button", name="Study", exact=True).click()
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    panel.get_by_role("button", name="Flashcards", exact=True).click()
    panel.get_by_role("button", name="Generate flashcards").click()
    panel.get_by_role("button", name="Flip card").click()
    expect(panel.get_by_text("Displacement per time.")).to_be_visible()
    language.select_option("ta")
    expect(panel.get_by_text("காலத்திற்கான இடப்பெயர்ச்சி.")).to_be_visible()
    panel.get_by_role("button", name="Know it", exact=True).click()
    expect(panel.get_by_text("1 known · 0 to review · 1 unrated")).to_be_visible()
    language.select_option("")
    panel.get_by_role("button", name="Shuffle").click()
    expect(panel.get_by_text("Give the unit.")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Study", exact=True).click()
    panel.get_by_role("button", name="Flashcards", exact=True).click()
    expect(panel.get_by_text("1 known · 0 to review · 1 unrated")).to_be_visible()
    panel.get_by_role("button", name="Don't know", exact=True).click()
    expect(panel.get_by_text("1 known · 1 to review · 0 unrated")).to_be_visible()
    panel.get_by_role("button", name="Exam questions", exact=True).click()
    panel.get_by_role("button", name="Generate exam questions").click()
    expect(panel.get_by_role("heading", name="10-mark questions")).to_be_visible()
    panel.get_by_text("Model answer", exact=True).first.click()
    expect(panel.get_by_text("Use displacement divided by time.").first).to_be_visible()
    panel.get_by_role("button", name="Mind map", exact=True).click()
    panel.get_by_role("button", name="Generate mind map").click()
    panel.get_by_text("Units", exact=True).click()
    expect(panel.get_by_text("Metres per second.")).to_be_visible()
    panel.get_by_text("Units", exact=True).click()
    expect(panel.get_by_text("Metres per second.")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sample_chat(settings, question, history, sources):
    if "unrelated" in question:
        return Answer(points=[])
    source = next(s for s in sources if s["label"] == "Velocity.pdf · slide 1")
    return Answer(points=[SupportedPoint(answer="The slide relates distance to time.", source=source["id"],
                                         quote="Distance over time")])


def check_chat(page):
    page.get_by_role("button", name="Chat", exact=True).click()
    chat = page.get_by_role("region", name="Chat with the lecture")
    ask = chat.get_by_role("button", name="Ask question")
    expect(ask).to_be_disabled()
    chat.get_by_label("Your question").fill("What does the first slide say?")
    ask.click()
    expect(chat.get_by_text("The slide relates distance to time.")).to_be_visible()
    chat.get_by_role("button", name="Velocity.pdf · slide 1 · 00:03").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 3) < .1")
    chat.get_by_label("Your question").fill("Explain an unrelated concept.")
    ask.click()
    offer = chat.get_by_role("button", name="Get a general explanation")
    expect(offer).to_be_visible()
    expect(chat.get_by_role("heading", name="Not from this lecture")).to_be_hidden()
    offer.click()
    expect(chat.get_by_role("heading", name="Not from this lecture")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Chat", exact=True).click()
    expect(chat.get_by_text("The slide relates distance to time.")).to_be_visible()
    expect(chat.get_by_text("General background from the offline provider.")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sample_audio(settings, text, voice):
    if voice == "Puck":
        raise AIError("Gemini speech quota reached.")
    return recording()


def sample_translation(settings, language, phrases):
    if language == "te":
        raise AIError("Gemini quota reached. Wait and retry generation.")
    words = {"hi": {"Area": "क्षेत्रफल"}, "ta": {"Displacement per time.": "காலத்திற்கான இடப்பெயர்ச்சி."},
             "bn": {"My formula": "আমার সূত্র", "Distance": "দূরত্ব"}}
    return [words.get(language, {}).get(phrase, phrase) for phrase in phrases]


def check_translation(page):
    language = page.get_by_label("Notes & study language")
    language.select_option("bn")
    expect(page.get_by_role("heading", name="আমার সূত্র")).to_be_visible()
    expect(page.locator("article[data-category=summary]").get_by_text("দূরত্ব")).to_be_visible()
    formula = page.locator("article[data-category=formulas]")
    expect(formula.locator(".katex")).to_be_visible()
    formula.get_by_role("button", name="Seek to 00:02 for আমার সূত্র").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    language.select_option("te")
    expect(page.get_by_role("button", name="Retry translation")).to_be_visible()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    language.select_option("")
    expect(formula.get_by_role("button", name="Edit section")).to_be_visible()


def check_listen(page):
    page.get_by_role("button", name="Listen", exact=True).click()
    panel = page.get_by_role("region", name="Listen mode")
    expect(panel.get_by_label("Notes section").locator("option:checked")).to_have_text("summary")
    panel.get_by_label("Notes section").select_option(label="My formula")
    panel.get_by_label("Playback speed").select_option("1.5")
    panel.get_by_role("button", name="Listen to section").click()
    audio = panel.get_by_label("Section narration")
    expect(audio).to_be_visible()
    page.wait_for_function("document.querySelector('[aria-label=\"Section narration\"]').readyState >= 1")
    assert audio.evaluate("e => e.playbackRate") == 1.5
    audio.evaluate("e => e.pause()")
    assert audio.evaluate("e => e.paused")
    panel.get_by_label("Playback speed").select_option("0.75")
    assert audio.evaluate("e => e.playbackRate") == .75
    with page.expect_download() as download:
        panel.get_by_role("link", name="Download WAV").click()
    assert download.value.path().read_bytes() == recording()

    # Headless Chrome may have no installed voices. Observe the browser speech calls deterministically.
    page.evaluate("""() => {
      const speech = Object.assign(new EventTarget(), {
        paused: false, getVoices: () => [],
        speak(u) { window.lastSpoken = { text: u.text, rate: u.rate }; },
        pause() { this.paused = true; }, resume() { this.paused = false; },
        cancel() { window.cancelledSpeech = true; }
      });
      Object.defineProperty(window, "speechSynthesis", { configurable: true, value: speech });
    }""")
    panel.get_by_label("Gemini voice").select_option("Puck")
    panel.get_by_role("button", name="Listen to section").click()
    pause = panel.get_by_role("button", name="Pause browser voice")
    expect(pause).to_be_visible()
    assert page.evaluate("lastSpoken.rate === .75 && lastSpoken.text.includes('My formula')")
    expect(panel.get_by_text("Gemini speech quota reached.")).to_be_visible()
    expect(panel.get_by_role("link", name="Download WAV")).to_have_count(0)
    pause.click()
    assert page.evaluate("speechSynthesis.paused")
    panel.get_by_role("button", name="Resume browser voice").click()
    assert not page.evaluate("speechSynthesis.paused")
    panel.get_by_label("Playback speed").select_option("2")
    assert page.evaluate("lastSpoken.rate === 2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("window.cancelledSpeech = false")
    page.get_by_role("button", name="Notes", exact=True).click()
    assert page.evaluate("window.cancelledSpeech")


def check_export(page, port):
    page.get_by_role("button", name="Export & share").click()
    panel = page.get_by_role("region", name="Export and share")
    expect(panel.locator(".katex").first).to_be_visible()
    panel.get_by_label("Material", exact=True).select_option("summary")
    expect(panel.get_by_role("heading", name="summary", exact=True)).to_be_visible()
    # Exercise the copy handler without overwriting the user's operating-system clipboard.
    page.evaluate("Object.defineProperty(navigator, 'clipboard', { configurable:true, value:{writeText: async t => window.copiedText=t} })")
    panel.get_by_role("button", name="Copy text", exact=True).click()
    assert "Distance" in page.evaluate("window.copiedText")
    for value in ["md", "txt", "pdf"]:
        panel.get_by_label("File format").select_option(value)
        with page.expect_download(timeout=45000) as download:
            panel.get_by_role("button", name="Download file").click()
        data = download.value.path().read_bytes()
        assert download.value.suggested_filename.endswith("." + value)
        if value == "pdf":
            assert data.startswith(b"%PDF")
        else:
            assert b"Distance" in data
    panel.get_by_role("button", name="Create share link").click()
    link = panel.get_by_label("Active link", exact=False)
    expect(link).to_be_visible()
    guest = page.context.browser.new_page()
    # Route the public reader to the same disposable API as the owner.
    guest.route("**/api/shared/read", lambda route: route.fulfill(response=route.fetch(
        url=f"http://127.0.0.1:{port}/api/shared/read")))
    guest.goto(link.input_value())
    expect(guest.get_by_text("Distance", exact=True)).to_be_visible()
    expect(guest.get_by_role("button")).to_have_count(0)
    panel.get_by_role("button", name="Turn off link").click()
    expect(link).to_have_count(0)
    guest.reload()
    expect(guest.get_by_text("This share link is unavailable.")).to_be_visible()
    guest.close()


def check_notes(page, port):
    page.get_by_role("button", name="Notes", exact=True).click()
    page.get_by_role("button", name="Generate notes", exact=True).click()
    formula = page.locator("article[data-category=formulas]")
    expect(formula.locator(".katex")).to_be_visible(timeout=15000)
    formula.get_by_role("button", name="Seek to 00:02 for Velocity").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    formula.get_by_role("button", name="Edit section").click()
    formula.get_by_role("textbox", name="Heading").fill("My formula")
    formula.get_by_role("button", name="Save section").click()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    topic = page.locator("article[data-category=topic]")
    topic.get_by_role("button", name="Regenerate section").click()
    expect(topic.get_by_role("heading", name="Revised")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_listen(page)
    check_translation(page)
    check_slides(page)
    check_chat(page)
    check_study(page)
    check_export(page, port)
    page.get_by_role("button", name="Transcript", exact=True).click()
    page.get_by_label("Edit line 1").click()
    page.get_by_label("Transcript text", exact=True).fill("One more correction")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_text("One more correction", exact=True)).to_be_visible()
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(page.get_by_role("button", name="Refresh all notes")).to_be_visible()

    # The same source can also back an independent meeting with structured actions.
    receipt = page.request.post(f"http://127.0.0.1:{port}/api/uploads?kind=meeting&language=en",
                                data=recording(), headers={"X-File-Name": "meeting.wav", "Content-Type": "application/octet-stream"})
    assert receipt.status == 202
    lecture = receipt.json()["lecture_id"]
    assert page.request.post(f"http://127.0.0.1:{port}/api/lectures/{lecture}/transcript").status == 202
    page.goto(BASE + "/lectures/" + lecture)
    page.get_by_role("button", name="Chat", exact=True).click()
    expect(page.get_by_text("Ask about a passage, an edited note, or a slide.", exact=False)).to_be_visible()
    expect(page.get_by_text("The slide relates distance to time.")).to_be_hidden()
    page.get_by_role("button", name="Notes", exact=True).click()
    page.get_by_role("button", name="Generate notes", exact=True).click()
    actions = page.locator("article[data-category=actions]")
    expect(actions.get_by_text("Measure distance", exact=True)).to_be_visible()
    actions.get_by_role("button", name="Edit section").click()
    actions.get_by_role("textbox", name="owner").fill("Mira")
    actions.get_by_role("button", name="Save section").click()
    expect(actions.get_by_text("Mira", exact=True)).to_be_visible()


def check(browser, port):
    page = browser.new_page(viewport={"width": 375, "height": 800}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    route_api(page, port)
    page.goto(BASE + "/new")
    page.get_by_role("link", name="Create an account").click()
    page.get_by_label("Email", exact=True).fill("reader@example.test")
    page.get_by_label("Password", exact=True).fill("test-browser-password")
    expect(page.locator("form")).to_have_attribute("method", "post")
    page.get_by_role("button", name="Create account").click()
    page.wait_for_url(BASE + "/new", timeout=20000)
    expect(page.get_by_role("button", name="Drop your recording here or choose a file")).to_be_enabled()
    page.locator('input[type="file"]').set_input_files({"name": "Transcript test.wav", "mimeType": "audio/wav",
                                                        "buffer": recording()})
    page.get_by_role("combobox", name="Language").select_option("hinglish")
    page.get_by_role("button", name="Upload recording").click()
    page.get_by_role("link", name="Open transcript").click(timeout=30000)
    page.get_by_role("button", name="Generate transcript").click()
    second = page.get_by_role("button", name="00:02 Speaker 2 Mixed language answer")
    expect(second).to_be_visible(timeout=15000)
    media = page.get_by_label("Recording playback")
    page.wait_for_function("document.querySelector('audio')?.readyState >= 1")
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("ArrowRight")
    assert media.evaluate("e => Math.abs(e.currentTime - Math.min(5, e.duration)) < .1")
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("Space")
    page.wait_for_function("!document.querySelector('audio').paused")
    page.keyboard.press("Space")
    assert media.evaluate("e => e.paused")
    second.click()
    expect(page.locator("li[aria-current=time]")).to_contain_text("Mixed language answer")
    assert 1.95 <= media.evaluate("e => e.currentTime") <= 2.05
    media.evaluate("async e => { e.currentTime = 0; await e.play(); }")
    expect(page.locator("li[aria-current=time]")).to_contain_text("Opening question")
    media.evaluate("e => e.pause()")
    page.get_by_label("Search transcript").fill("missing")
    expect(page.get_by_text("No matching lines.")).to_be_visible()
    page.get_by_label("Search transcript").fill("mixed")
    page.get_by_label("Edit line 2").click()
    page.get_by_label("Transcript text", exact=True).fill("Corrected answer")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_text("No matching lines.")).to_be_visible()
    page.get_by_label("Search transcript").fill("")
    page.get_by_label("Rename Speaker 2").click()
    page.get_by_label("Speaker name", exact=True).fill("Asha")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_role("button", name="00:02 Asha Corrected answer")).to_be_visible()
    page.reload()
    expect(page.get_by_role("button", name="00:02 Asha Corrected answer")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_notes(page, port)
    page.goto(BASE + "/library")
    card = page.locator("article").filter(has=page.get_by_role("link", name="Transcript test", exact=True))
    card.get_by_role("button", name="Move to folder").click()
    card.get_by_label("Folder name").fill("Physics")
    card.get_by_role("button", name="Save folder").click()
    expect(card.get_by_text("Physics", exact=True)).to_be_visible()
    card.get_by_role("button", name="Favourite Transcript test").click()
    expect(card.get_by_role("button", name="Favourite Transcript test")).to_have_attribute("aria-pressed", "true")
    page.get_by_label("Search recordings").fill("One more correction")
    page.get_by_role("button", name="Favourites", exact=True).click()
    expect(card).to_be_visible()
    page.once("dialog", lambda dialog: dialog.dismiss())
    card.get_by_role("button", name="Delete").click()
    expect(card).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    card.get_by_role("button", name="Delete").click()
    expect(card).to_have_count(0)
    page.get_by_role("link", name="Settings", exact=True).click()
    page.get_by_label("Dark", exact=True).check()
    page.reload()
    expect(page.get_by_label("Dark", exact=True)).to_be_checked()
    page.get_by_role("link", name="View account usage").click()
    expect(page.get_by_text("Minutes processed", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("link", name="My library", exact=True).click()
    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
    assert not errors, errors
    page.close()


def check_youtube(browser, port):
    page = browser.new_page()
    assert page.request.post(f"http://127.0.0.1:{port}/api/auth/login",
                             data=dict(email="reader@example.test", password="test-browser-password")).ok
    route_api(page, port)
    # Model the iframe API's callbacks deterministically without contacting YouTube.
    page.route("https://www.youtube.com/iframe_api", lambda route: route.fulfill(
        content_type="application/javascript", body="""
        window.YT = { Player: class {
          constructor(node, options) { this.seconds = 0; setTimeout(options.events.onReady, 0); }
          seekTo(seconds) { this.seconds = seconds; }
          getCurrentTime() { return this.seconds; }
          getDuration() { return 5; }
          getPlayerState() { return this.playing ? 1 : 2; }
          playVideo() { this.playing = true; document.body.dataset.playing = "yes"; }
          pauseVideo() { this.playing = false; document.body.dataset.playing = "no"; }
          destroy() {}
        }};
        window.onYouTubeIframeAPIReady();
    """))
    page.goto(BASE + "/new#youtube")
    page.get_by_label("Public YouTube link").fill("https://www.youtube.com/watch?v=aBcD_12-xYz")
    page.get_by_role("button", name="Add YouTube video").click()
    page.get_by_role("link", name="Open transcript").click()
    page.get_by_role("button", name="Generate transcript").click()
    page.get_by_role("button", name="00:02 Speaker 2 Mixed language answer").click()
    expect(page.locator("li[aria-current=time]")).to_contain_text("Mixed language answer")
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("Space")
    expect(page.locator("body")).to_have_attribute("data-playing", "yes")
    page.keyboard.press("Space")
    expect(page.locator("body")).to_have_attribute("data-playing", "no")
    page.close()


def main():
    with temporary_api(stt_model="offline-test", llm_model="offline-test", tts_model="offline-test") as port:
        with patch("app.pipeline.transcribe.transcribe_chunk", return_value=LINES), \
                patch("app.routes.youtube.describe_youtube", return_value="Sample video"), \
                patch("app.pipeline.notes.compose", side_effect=sample_notes), \
                patch("app.pipeline.listen.synthesize", side_effect=sample_audio), \
                patch("app.pipeline.translation.translate", side_effect=sample_translation), \
                patch("app.pipeline.study.generate_material", side_effect=sample_study), \
                patch("app.pipeline.chat.embed", side_effect=lambda settings, texts: [[1., 0.] for _ in texts]), \
                patch("app.pipeline.chat.answer", side_effect=sample_chat), \
                patch("app.pipeline.chat.general_explanation", return_value="General background from the offline provider."), \
                patch("app.pipeline.slides.read_slide", return_value=SlideReading(title="Velocity",
                      text="Distance over time", bullets=[], visual="", formulas=["v=d/t"])), sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                check(browser, port)
                check_youtube(browser, port)
            finally:
                browser.close()


if __name__ == "__main__":
    main()
    print("Passed lecture workspace, three export downloads, clipboard handling, guest sharing, link revocation and library checks.")
