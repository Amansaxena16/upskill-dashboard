"""Record a ~60 s silent walkthrough of the app with timed subtitles.

Run (app on http://localhost:5173, fresh seed):
    uv run --with playwright python demo/record_demo.py
Outputs demo/out/raw.webm and demo/out/demo.srt; demo/make_video.sh burns them into demo.mp4.
"""

import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:5173"
OUT = Path(__file__).parent / "out"
W, H = 1440, 900

# A visible cursor: headless recordings don't draw the mouse.
CURSOR_JS = """
window.addEventListener('DOMContentLoaded', () => {
  const c = document.createElement('div');
  c.style.cssText = 'position:fixed;left:0;top:0;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;' +
    'background:rgba(217,72,15,.35);border:2px solid #D9480F;z-index:99999;pointer-events:none;' +
    'transition:transform .12s;';
  document.body.appendChild(c);
  document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
  document.addEventListener('mousedown', () => c.style.transform = 'scale(.6)');
  document.addEventListener('mouseup', () => c.style.transform = 'scale(1)');
});
"""

cues: list[tuple[float, str]] = []
t0 = 0.0


def say(text: str, hold: float) -> None:
    """Start a subtitle now and keep it on screen for `hold` seconds."""
    cues.append((time.monotonic() - t0, text))
    time.sleep(hold)


def move_to(page, locator, steps=25):
    box = locator.bounding_box()
    page.mouse.move(box["x"] + min(box["width"] / 2, 120), box["y"] + box["height"] / 2, steps=steps)


def click(page, locator):
    move_to(page, locator)
    time.sleep(0.25)
    locator.click()


def srt_time(s: float) -> str:
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main() -> None:
    global t0
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(
            viewport={"width": W, "height": H},
            record_video_dir=str(OUT),
            record_video_size={"width": W, "height": H},
        )
        ctx.add_init_script(CURSOR_JS)
        page = ctx.new_page()
        t0 = time.monotonic()  # video starts with the page
        page.goto(BASE)
        page.get_by_text("Rohan Mehta").first.wait_for()
        page.mouse.move(W / 2, H / 2)

        # 1. Learner list
        say("Upskill: a dashboard for coaches at Path Saathi.", 3.5)
        say("Coach Meera sees her 4 learners, the most urgent first.", 3.5)
        move_to(page, page.locator(".learner-row", has_text="Rohan Mehta"))
        say("Rohan hasn't been active for 8 days, so he is at risk.", 3.5)
        move_to(page, page.locator(".learner-row", has_text="Priya Nair"))
        say("Priya is on track, but will be at risk in 9 hours.", 3.5)

        # 2. Learner page
        click(page, page.locator(".learner-row", has_text="Rohan Mehta").get_by_text("Rohan Mehta"))
        page.get_by_text("My courses").wait_for()
        say("Each learner's page shows goals, earned skills and the last 7 days.", 4)
        page.mouse.wheel(0, 380)
        say("My courses: % complete and status. Building Dashboards is 25% done and idle.", 4.5)
        page.mouse.wheel(0, 300)
        say("Recommend next: finish Building Dashboards, because it teaches his goal.", 4.5)

        # 3. Enroll
        click(page, page.locator(".rail").get_by_text("Aman Saxena"))
        page.get_by_text("My courses").wait_for()
        page.mouse.wheel(0, 650)
        time.sleep(0.6)
        say("Aman wants to learn SQL. He can start SQL Fundamentals now.", 3.5)
        enroll = page.get_by_role("button", name="Enroll", exact=False).first
        move_to(page, enroll)
        time.sleep(0.4)
        enroll.click()
        say("One click to enroll. The page updates instantly.", 4)

        # 4. Follow-up
        box = page.locator("#note-body")
        box.scroll_into_view_if_needed()
        click(page, box)
        box.press_sequentially("Called Aman, he starts SQL tonight.", delay=35)
        click(page, page.get_by_role("button", name="Save follow-up"))
        say("Coaches log follow-ups, so nobody chases the same learner twice.", 4)

        # 5. Switch coach
        page.mouse.wheel(0, -3000)
        time.sleep(0.5)
        click(page, page.locator(".profile__button"))
        say("Switch coach from the profile menu.", 2.5)
        click(page, page.get_by_role("menuitemradio", name="Coach Arjun"))
        page.get_by_text("Kabir Shah").first.wait_for()
        say("Coach Arjun runs Center B, so he sees only his own learner.", 4)
        move_to(page, page.locator(".learner-row", has_text="Kabir Shah"))
        say("Kabir has no courses yet, so the app suggests where to start.", 4)
        say("Built with Django, PostgreSQL and React.", 3.5)

        end = time.monotonic() - t0
        video = page.video
        ctx.close()
        browser.close()
        Path(video.path()).rename(OUT / "raw.webm")

    lines = []
    for i, (start, text) in enumerate(cues):
        stop = cues[i + 1][0] if i + 1 < len(cues) else end
        lines += [str(i + 1), f"{srt_time(start)} --> {srt_time(stop - 0.05)}", text, ""]
    (OUT / "demo.srt").write_text("\n".join(lines))
    print(f"recorded {end:.1f}s, {len(cues)} subtitles")


if __name__ == "__main__":
    main()
