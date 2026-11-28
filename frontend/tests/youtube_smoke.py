"""Check YouTube job presentation in Chrome without calling Gemini."""
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3000"
URL = "https://www.youtube.com/watch?v=aBcD_12-xYz"


def run(browser):
    page = browser.new_page(viewport={"width": 375, "height": 800})
    page.route("**/api/auth/me", lambda route: route.fulfill(json={"email": "viewer@example.test"}))
    job = {"id": "browser-test", "status": "done", "percent": 100, "step": "YouTube source ready",
           "error": None, "youtube": {"url": URL, "label": "Fourier series"}}
    submissions = []

    def submit(route):
        submissions.append(route.request.post_data_json)
        route.fulfill(json={"lecture_id": "example", "job_id": job["id"], "reused": False}, status=202)

    page.route("**/api/youtube", submit)
    page.route("**/api/jobs/browser-test", lambda route: route.fulfill(json=job))
    page.goto(BASE + "/new#youtube")
    expect(page.get_by_role("button", name="Add YouTube video")).to_be_disabled()
    page.get_by_label("Public YouTube link").fill(URL)
    page.get_by_role("button", name="Add YouTube video").click()
    link = page.get_by_role("link", name="Open source on YouTube")
    expect(link).to_have_attribute("href", URL)
    expect(page.get_by_text("Fourier series")).to_be_visible()
    assert submissions[0]["url"] == URL
    assert page.get_by_role("progressbar", name="File transfer").count() == 0
    page.reload()
    expect(link).to_be_visible()

    job.update(status="failed", error="Please upload your own recording.", step="Link unavailable")
    page.reload()
    expect(page.get_by_role("alert").filter(has_text="own recording")).to_be_visible()
    page.get_by_role("button", name="Upload my own recording").click()
    expect(page.get_by_role("button", name="Drop your recording here or choose a file")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            run(browser)
            print("Passed YouTube submission, success, refresh, upload fallback, and mobile checks.")
        finally:
            browser.close()
