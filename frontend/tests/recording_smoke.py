"""Run against the local app with Chrome installed. Uses Chrome's synthetic audio device."""
from local_api import route_api, temporary_api
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3000"


def check_recording(browser, port):
    context = browser.new_context(permissions=["microphone"])
    page = context.new_page()
    route_api(page, port)
    assert page.request.post(f"http://127.0.0.1:{port}/api/auth/signup",
                             data={"email": "mic@example.test", "password": "mic-test-password"}).ok
    page.goto(BASE)
    pause_art = page.get_by_role("button", name="Pause signal animation")
    pause_art.click()
    expect(page.get_by_role("button", name="Play signal animation")).to_be_visible()
    scene = page.locator(".lens-scene canvas")
    paused = scene.evaluate("canvas => canvas.toDataURL()")
    page.wait_for_timeout(200)
    assert scene.evaluate("canvas => canvas.toDataURL()") == paused
    page.get_by_role("button", name="Play signal animation").click()
    page.wait_for_function("before => document.querySelector('canvas').toDataURL() !== before", arg=paused)
    page.get_by_role("heading", name="Split", exact=True).scroll_into_view_if_needed()
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    expect(page.locator(".story-visual")).to_have_attribute("data-step", "2")
    page.get_by_role("link", name="Record live", exact=True).click()
    start = page.get_by_role("button", name="Start recording")
    expect(start).to_be_disabled()
    box = page.get_by_role("checkbox")
    box.focus()
    box.press("Space")
    start.press("Enter")
    pause = page.get_by_role("button", name="Pause", exact=True)
    expect(pause).to_be_visible()
    page.wait_for_function("document.querySelector('meter').value > 0")
    timer = page.get_by_label("Recording time")
    expect(timer).not_to_have_text("00:00")
    pause.click()
    frozen = timer.inner_text()
    page.wait_for_timeout(1150)
    expect(timer).to_have_text(frozen)
    page.get_by_role("button", name="Resume").click()
    expect(timer).not_to_have_text(frozen)
    page.get_by_role("button", name="Stop recording").click()
    expect(page.get_by_label("Recorded audio preview")).to_be_visible()
    expect(box).not_to_be_checked()
    expect(start).to_be_disabled()
    page.get_by_label("Title", exact=True).fill("F2 synthetic microphone test")
    page.get_by_role("button", name="Upload recording", exact=True).click()
    expect(page.get_by_text("Media ready", exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text("16 kHz", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Media ready", exact=True)).to_be_visible()
    context.close()


def check_mobile_and_denial(browser, port):
    context = browser.new_context(viewport={"width": 375, "height": 780}, reduced_motion="reduce")
    # Make permission denial deterministic without touching the machine's real microphone.
    context.add_init_script("""navigator.mediaDevices.getUserMedia = async () => {
      throw new DOMException("Permission denied", "NotAllowedError");
    };""")
    page = context.new_page()
    route_api(page, port)
    assert page.request.post(f"http://127.0.0.1:{port}/api/auth/login",
                             data={"email": "mic@example.test", "password": "mic-test-password"}).ok
    page.goto(BASE)
    expect(page.get_by_role("button", name="Pause signal animation")).to_be_hidden()
    assert page.locator(".lens-scene").evaluate("el => getComputedStyle(el).animationName") == "none"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("link", name="Record live", exact=True).click()
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Start recording").click()
    expect(page.get_by_role("alert").filter(has_text="permission was denied")).to_be_visible()
    page.get_by_role("button", name="Upload file").click()
    expect(page.get_by_role("button", name="Drop your recording here or choose a file")).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    context.close()


if __name__ == "__main__":
    with temporary_api() as port, sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True,
                                             args=["--use-fake-device-for-media-stream",
                                                   "--use-fake-ui-for-media-stream"])
        try:
            check_recording(browser, port)
            check_mobile_and_denial(browser, port)
            print("Passed recording, media processing, motion, mobile and permission checks.")
        finally:
            browser.close()
