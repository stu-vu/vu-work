"""
VU LMS - YouTube Video Link Harvester
======================================

Maqsad: VU LMS course ke andar har lesson mein jo "Video" tabs hain,
unke peeche jo asal YouTube video chal raha hai, uska link nikal kar,
aur "Reading" tab mein jo article/slide links hain unki ASAL FILES
(PDF/PPTX/etc) khud download kar ke - ek organized folder + (.json +
.txt) manifest mein save karna, taake baad mein dekhne/transcription/
study ke liye sab kuch aapke PC pe ready ho.

NOTE: Yeh script Pre-Assessment/Post-Assessment (quiz) content ko
chuta hi nahi - woh timed/graded assessments hain aur unhe scrape
karna scope se bahar hai (yeh permanent decision hai, dobara nahi
poochna).

KAISE KAAM KARTA HAI:
  1. Yeh script ek Chrome browser khol degi.
  2. Aap khud us browser mein apna VU ID/Password daal kar LOGIN
     karenge, aur jis course/lesson se shuru karna hai wahan tak khud
     navigate kar lenge. (Password kabhi bhi is script ya kisi file
     mein save nahi hota - mukammal control aapke pass hai.)
  3. Terminal mein wapas aa kar ENTER dabayen - script current lesson
     ke saare "Video" tabs khud ek-ek click karke YouTube link nikal
     legi.
  4. Phir khud agle lesson pe navigate karein, terminal mein dobara
     ENTER dabayen - yehi cycle chalta rahega.
  5. Jab sab lessons scan ho jayen, 'done' likh kar exit karein.

ZAROORI NOTE:
  - Sirf wahi "Video" tabs mil sakti hain jo aapke account mein abhi
    UNLOCKED/accessible hain. Aage ke locked tabs "not_found" mark ho
    jayengi - unhe baad mein (unlock hone ke baad) dobara scan kiya ja
    sakta hai, isi script ko phir se chala kar.
  - Yeh common LMS tab-layout patterns pe based hai (icon + "Video"
    text wale tabs, YouTube <iframe>). Agar selectors match na karein
    to mujhe batayen (jo terminal pe print ho, ya inspect-element se
    HTML), main adjust kar dunga.

INSTALL (ek dafa, terminal mein):
    pip install -U selenium --break-system-packages
    (Windows/Mac par sirf: pip install -U selenium)

    Note: Selenium 4.6+ khud-ba-khud aapke installed Chrome version ke
    mutabiq sahi chromedriver dhoond/download kar leta hai (Selenium
    Manager) - alag se webdriver-manager package ki zaroorat nahi.

RUN:
    python vu_lms_video_link_harvester.py
"""

import re
import os
import json
import time
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

WAIT_AFTER_CLICK = 2.5   # seconds - video iframe load hone ka wait time
DOWNLOAD_TIMEOUT = 25    # seconds - file download complete hone ka max wait


def get_youtube_src(driver):
    """Page ke iframes mein se YouTube wala src dhoondta hai.

    IMPORTANT: Kuch LMS sab tabs ke players ek saath DOM mein bana dete
    hain (inactive tabs hidden rehte hain via CSS), is liye sirf
    'pehla mila' iframe lena galat hai - hamesha tab-1 wala mil jata
    hai. Yahan pehle VISIBLE (is_displayed) youtube-iframe ko priority
    dete hain; agar koi visible na mile to last-resort fallback ke
    tor par koi bhi match return karte hain.
    """
    any_match = None
    for f in driver.find_elements(By.TAG_NAME, "iframe"):
        src = (f.get_attribute("src") or f.get_attribute("data-src") or "")
        if "youtube.com" not in src and "youtu.be" not in src:
            continue
        if any_match is None:
            any_match = src
        try:
            if f.is_displayed():
                return src
        except Exception:
            continue
    return any_match


def extract_video_id(url):
    m = re.search(r"(?:embed/|v=|youtu\.be/)([a-zA-Z0-9_-]{11})", url)
    return m.group(1) if m else None


def try_click_play(driver):
    """Agar video lazy-load hai (iframe abhi nahi bana), play button click karne ki koshish."""
    candidates = driver.find_elements(
        By.XPATH,
        "//*[contains(translate(@class,'PLAY','play'),'play') or "
        "contains(translate(@aria-label,'PLAY','play'),'play')]"
    )
    for c in candidates:
        try:
            c.click()
            time.sleep(1.5)
            return
        except Exception:
            continue


def get_lesson_label(driver):
    """Lesson ka heading text dhoondta hai (e.g. 'Lesson 11 : Theme 11 ...')."""
    try:
        for el in driver.find_elements(By.XPATH, "//*[contains(text(),'Lesson')]"):
            txt = el.text.strip()
            if txt.lower().startswith("lesson") and 3 < len(txt) < 200:
                return txt
    except Exception:
        pass
    return f"Lesson (unlabeled) @ {time.strftime('%H:%M:%S')}"


NEXT_BUTTON_XPATHS = [
    "//i[contains(@class,'fa-angle-right')]",
    "//i[contains(@class,'fa-chevron-right')]",
    "//i[contains(@class,'fa-arrow-right')]",
    "//i[contains(@class,'fa-caret-right')]",
    "//i[contains(@class,'bi-chevron-right')]",
    "//i[contains(@class,'bi-arrow-right')]",
    "//i[contains(@class,'ki-right')]",
    "//i[contains(@class,'ki-arrow-right')]",
    "//*[contains(@title,'Next') or contains(@title,'next')]",
    "//*[contains(@onclick,'Next') or contains(@onclick,'next')]",
    "//button[normalize-space(.)='>' or normalize-space(.)='›' or normalize-space(.)='❯']",
    "//a[normalize-space(.)='>' or normalize-space(.)='›' or normalize-space(.)='❯']",
]


def find_next_lesson_button(driver):
    """Lesson header ke '>' (next) button ko kuch common patterns se dhoondta hai
    (yeh guesswork hai - site ka exact button nahi dekha gaya, isi liye heuristic)."""
    for xp in NEXT_BUTTON_XPATHS:
        try:
            elements = driver.find_elements(By.XPATH, xp)
        except Exception:
            continue
        for el in elements:
            try:
                if el.is_displayed():
                    return el
            except Exception:
                continue
    return None


def go_to_next_lesson(driver, settle_time=10):
    """Next-lesson button click karta hai aur confirm karta hai ke lesson
    label genuinely change hua. True/False return karta hai (success ya nahi)."""
    before_label = get_lesson_label(driver)

    def settled():
        for _ in range(settle_time):
            time.sleep(1)
            if get_lesson_label(driver) != before_label:
                return True
        return False

    # Method 1 (most reliable) - VULMS ka asal next-lesson control seedha
    # postback se fire karo. Heuristic icon-click se zyada reliable hai
    # kyunki yeh koi visibility/overlay issue ka shikaar nahi hota.
    try:
        driver.execute_script("__doPostBack('ctl00$MainContent$lbtnNextLesson','')")
        if settled():
            return True
    except Exception:
        pass

    # Method 2 - same button, id se direct click (agar postback fail ho)
    try:
        btn = driver.find_element(By.ID, "lbtnNextLesson")
        try:
            btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn)
        if settled():
            return True
    except Exception:
        pass

    # Method 3 (last resort) - purana heuristic icon-guessing
    btn = find_next_lesson_button(driver)
    if not btn:
        return False
    try:
        try:
            btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn)
    except Exception:
        return False

    return settled()


def get_video_tabs(driver):
    """Current lesson ke andar saare 'Video' tab buttons (innermost match) dhoondta hai."""
    return driver.find_elements(
        By.XPATH,
        "//*[normalize-space(.)='Video' and not(.//*[normalize-space(.)='Video'])]"
    )


def debug_dump(driver, label, search_text="Reading Content"):
    """Jab kuch expected na mile, yeh khud relevant HTML nikal kar dikhata hai -
    poora page ek file mein save hota hai, aur 'search_text' ke ird-gird ke
    ancestor elements ka outerHTML seedha terminal pe print hota hai, taake
    manually inspect-element karne ki zaroorat na pade."""
    ts = datetime.datetime.now().strftime("%H%M%S")
    fname = f"debug_{label}_{ts}.html"
    try:
        with open(fname, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print(f"  [DEBUG] Poora page HTML save ho gaya: {fname}")
    except Exception as e:
        print(f"  [DEBUG] HTML save nahi ho saka: {e}")

    try:
        matches = driver.find_elements(By.XPATH, f"//*[contains(text(),'{search_text}')]")
        if not matches:
            print(f"  [DEBUG] '{search_text}' text page pe kahin nahi mila.")
            return
        el = matches[0]
        for level in range(5):
            outer = (el.get_attribute("outerHTML") or "")[:800]
            print(f"  [DEBUG] Ancestor level {level} outerHTML (first 800 chars):")
            print("  " + outer.replace("\n", " "))
            print("  ---")
            try:
                el = el.find_element(By.XPATH, "..")
            except Exception:
                break
    except Exception as e:
        print(f"  [DEBUG] outerHTML print karte waqt error: {e}")


def get_reading_tab(driver):
    """Current lesson ke andar 'Reading' tab button dhoondta hai (agar ho)."""
    matches = driver.find_elements(
        By.XPATH,
        "//*[normalize-space(.)='Reading' and not(.//*[normalize-space(.)='Reading'])]"
    )
    return matches[0] if matches else None


def get_reading_links(driver, max_levels_up=6):
    """'Reading Content' panel ke andar jo IFRAME hai usme switch kar ke,
    uske andar se links nikalta hai (asal links iframe ke andar hote hain,
    bahar nahi)."""
    headings = driver.find_elements(By.XPATH, "//*[contains(text(),'Reading Content')]")
    if not headings:
        print("  'Reading Content' heading nahi mili - links extract nahi ho sakte.")
        return []

    container = headings[0]
    iframe = None
    for _ in range(max_levels_up):
        try:
            container = container.find_element(By.XPATH, "..")
        except Exception:
            break
        found = container.find_elements(By.TAG_NAME, "iframe")
        if found:
            iframe = found[0]
            break

    if not iframe:
        print("  Reading panel ke andar koi iframe nahi mila.")
        return []

    links = []
    try:
        driver.switch_to.frame(iframe)
        anchors = driver.find_elements(By.XPATH, "//a[@href]")
        for a in anchors:
            try:
                if not a.is_displayed():
                    continue
            except Exception:
                continue
            href = a.get_attribute("href") or ""
            if not href or href.startswith("javascript:"):
                continue
            text = a.text.strip() or "(no text)"
            links.append({"text": text, "url": href})

        if not links:
            # iframe ke andar bhi links na milein to uska HTML dump kar dete hain
            ts = datetime.datetime.now().strftime("%H%M%S")
            fname = f"debug_reading_iframe_{ts}.html"
            try:
                with open(fname, "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print(f"  [DEBUG] Iframe ke andar 0 links - uska HTML save kiya: {fname}")
            except Exception:
                pass
    except Exception as e:
        print(f"  Iframe ke andar links dhoondte waqt error: {e}")
    finally:
        driver.switch_to.default_content()

    return links


def safe_filename(name, maxlen=80):
    name = re.sub(r'[\\/*?:"<>|]', "_", name).strip()
    return (name[:maxlen] if name else "file").rstrip("._ ") or "file"


def wait_for_new_file(directory, before_set, timeout=DOWNLOAD_TIMEOUT):
    """Download folder mein naya (mukammal, .crdownload nahi) file aane tak wait karta hai."""
    end_time = time.time() + timeout
    while time.time() < end_time:
        try:
            current = set(os.listdir(directory))
        except Exception:
            current = set()
        new_files = [
            f for f in (current - before_set)
            if not f.endswith(".crdownload") and not f.endswith(".tmp")
        ]
        if new_files:
            return new_files[0]
        time.sleep(0.5)
    return None


def download_link(driver, url, download_dir, dest_path_no_ext, timeout=DOWNLOAD_TIMEOUT):
    """Link ko naye tab mein khol kar download trigger karta hai, phir organized
    naam se move kar deta hai. Agar koi file download na ho (e.g. yeh link asal
    mein ek viewer/HTML page hai jisme seedha lecture text hai - jaise 'online
    contents' wale links), uska visible TEXT nikal kar .txt mein save karta hai
    taake content kahin na khoye."""
    before = set(os.listdir(download_dir))
    main_window = driver.current_window_handle

    driver.execute_script("window.open(arguments[0], '_blank');", url)
    time.sleep(1)

    opened_new_tab = False
    for h in driver.window_handles:
        if h != main_window:
            driver.switch_to.window(h)
            opened_new_tab = True
            break

    filename = wait_for_new_file(download_dir, before, timeout=timeout)
    saved_text_path = None

    if not filename and opened_new_tab:
        # File download nahi hua - shayad yeh text/HTML content page hai
        # (jaise "online contents" wale links). Visible text bacha lete hain.
        # NOTE: agar yeh ek multi-page navigator hai (Previous/TOC/Next jaisा),
        # to sirf pehla section milega - baqi manually dekhna parega.
        try:
            time.sleep(1.5)
            text = driver.find_element(By.TAG_NAME, "body").text.strip()
            if len(text) > 50:
                txt_path = dest_path_no_ext + ".txt"
                os.makedirs(os.path.dirname(txt_path), exist_ok=True)
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write(text)
                saved_text_path = txt_path
        except Exception:
            pass

    for h in list(driver.window_handles):
        if h != main_window:
            driver.switch_to.window(h)
            driver.close()
    driver.switch_to.window(main_window)

    if filename:
        src_path = os.path.join(download_dir, filename)
        ext = os.path.splitext(filename)[1] or ""
        final_path = dest_path_no_ext + ext
        try:
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            os.replace(src_path, final_path)
            return final_path
        except Exception:
            return src_path

    return saved_text_path


def scan_reading_tab(driver, download_dir, course_tag, lesson_label):
    """Reading tab click karta hai aur uske har link ki asal file download karta hai."""
    reading_links = []
    reading_tab = get_reading_tab(driver)
    if not reading_tab:
        print("  Reading tab page pe mila hi nahi.")
        debug_dump(driver, "no_reading_tab", search_text="Reading")
        return reading_links

    try:
        try:
            reading_tab.click()
        except Exception:
            driver.execute_script("arguments[0].click();", reading_tab)
        time.sleep(WAIT_AFTER_CLICK)
    except Exception as e:
        print(f"  Reading tab mila lekin click fail hua: {type(e).__name__}: {e}")
        debug_dump(driver, "reading_tab_click_fail", search_text="Reading")
        return reading_links

    raw_links = get_reading_links(driver)
    print(f"  Reading Content panel mein {len(raw_links)} link(s) mile.")
    if len(raw_links) == 0:
        debug_dump(driver, "reading_zero_links")
    if len(raw_links) > 6:
        print("  WARNING: yeh expected se zyada hai - scoping shayad poore page tak")
        print("  phail gayi hai. Sirf pehle 6 try karunga, baqi skip.")
        raw_links = raw_links[:6]

    lesson_folder = safe_filename(lesson_label)

    for r in raw_links:
        print(f"  Reading: {r['text']} -> download ho raha hai...")
        dest_base = os.path.join(download_dir, course_tag, lesson_folder, safe_filename(r["text"]))
        saved_path = download_link(driver, r["url"], download_dir, dest_base)
        if saved_path:
            print(f"    Saved: {saved_path}")
        else:
            print("    Direct file detect nahi hua (shayad viewer/HTML page hai) - link save kar liya.")
        reading_links.append({"text": r["text"], "url": r["url"], "downloaded_file": saved_path})

    return reading_links


def scan_current_lesson(driver, download_dir, course_tag, do_videos=True, do_reading=True):
    lesson_label = get_lesson_label(driver)
    print(f"\n--- {lesson_label} ---")

    videos = []
    if not do_videos:
        print("  (Video scanning skip kiya gaya.)")
    else:
        total = len(get_video_tabs(driver))
        print(f"  {total} 'Video' tab(s) mile.")

        for idx in range(total):
            tabs = get_video_tabs(driver)  # DOM refresh ho sakta hai, dobara fetch karo
            if idx >= len(tabs):
                break
            try:
                tabs[idx].click()
            except Exception:
                videos.append({"video_index": idx + 1, "status": "click_failed", "url": None})
                continue

            time.sleep(WAIT_AFTER_CLICK)
            src = get_youtube_src(driver)
            if not src:
                try_click_play(driver)
                src = get_youtube_src(driver)

            if src:
                vid_id = extract_video_id(src)
                url = f"https://www.youtube.com/watch?v={vid_id}" if vid_id else src
                print(f"  Video {idx + 1}: {url}")
                videos.append({"video_index": idx + 1, "status": "ok", "url": url})
            else:
                print(f"  Video {idx + 1}: nahi mila (locked ho sakta hai)")
                videos.append({"video_index": idx + 1, "status": "not_found", "url": None})

        # Sanity check: agar zyada tar videos ka URL same nikla, to kuch
        # selector/visibility detection mein masla hai - khabardar kar dein
        # taake galat data silently save na ho.
        found_urls = [v["url"] for v in videos if v["url"]]
        if len(found_urls) > 2 and len(set(found_urls)) == 1:
            print("  WARNING: Sab videos ka URL same aaya - yeh galat lag raha hai.")
            print("  Inspect-element se ek ACTIVE aur ek INACTIVE tab ka iframe HTML")
            print("  copy kar ke share karein taake selector fix kiya ja sake.")

    # Reading tab (articles/slides) - ab asal files bhi download hoti hain
    reading_links = []
    if not do_reading:
        print("  (Reading scanning skip kiya gaya.)")
    else:
        reading_links = scan_reading_tab(driver, download_dir, course_tag, lesson_label)

    return {"lesson": lesson_label, "videos": videos, "reading_links": reading_links}


def save_results(all_data, json_path, txt_path):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=2, ensure_ascii=False)

    with open(txt_path, "w", encoding="utf-8") as f:
        for lesson in all_data:
            f.write(f"# {lesson['lesson']}\n")
            for v in lesson["videos"]:
                if v["url"]:
                    f.write(v["url"] + "\n")
            for r in lesson.get("reading_links", []):
                f.write(f"[Reading] {r['text']}: {r['url']}\n")
            f.write("\n")


def main():
    print("\nChrome browser khul raha hai...")
    options = Options()
    options.add_experimental_option("prefs", {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,  # PDF inline-view ki jagah download ho
        "safebrowsing.enabled": True,
    })
    driver = webdriver.Chrome(options=options)
    driver.get("https://vulms.vu.edu.pk/")

    print("\nBrowser mein khud apna ID/Password se LOGIN karein.")
    input("Login complete hone ke baad ENTER dabayen... ")

    while True:  # ek iteration = ek course/subject
        course_tag = input("\nCourse code (e.g. MGT602): ").strip()
        if not course_tag:
            print("Course code khali nahi chal sakta, dobara likhen.")
            continue

        json_path = f"{course_tag}_video_links.json"
        txt_path = f"{course_tag}_video_links.txt"
        download_dir = os.path.abspath(f"{course_tag}_downloads")
        os.makedirs(download_dir, exist_ok=True)

        # Is course ke downloads isi folder mein jayen (Chrome ka default
        # download path runtime par change karte hain, naye course ke liye)
        driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": download_dir,
        })

        print(f"\nReading tab ki files yahan save hongi: {download_dir}")
        print(f"Ab '{course_tag}' ke jis lesson se shuru karna hai, wahan tak navigate kar lein.\n")

        mode = input(
            "Is course ke SAARE lessons ke liye kya scan karna hai? "
            "[1] Video+Reading dono (default), [2] Sirf Reading, [3] Sirf Video: "
        ).strip()
        do_videos = mode != "2"
        do_reading = mode != "3"

        all_data = []
        first_round = True
        lesson_count = 0
        MAX_LESSONS_PER_COURSE = 60

        try:
            while True:  # is course ke andar lesson-by-lesson scan
                if first_round:
                    input("Pehle lesson tak khud navigate kar ke, ENTER dabayen... ")
                    first_round = False
                else:
                    print("\n  Agle lesson pe khud jaane ki koshish kar raha hoon...")
                    moved = go_to_next_lesson(driver)
                    if not moved:
                        print("  'Next lesson' button khud-ba-khud nahi mila/kaam nahi kiya.")
                        debug_dump(driver, "next_button_not_found", search_text="Lesson")
                        cmd = input(
                            "  Khud agle lesson tak navigate kar ke ENTER dabayen "
                            "('done' = is course ke liye khatam): "
                        ).strip().lower()
                        if cmd == "done":
                            break

                lesson_count += 1
                if lesson_count > MAX_LESSONS_PER_COURSE:
                    print(f"  {MAX_LESSONS_PER_COURSE} lessons ho gaye - safety stop "
                          "(zyada hain to script ko isi lesson se dobara chala lein).")
                    break

                result = scan_current_lesson(driver, download_dir, course_tag, do_videos, do_reading)
                all_data.append(result)
                save_results(all_data, json_path, txt_path)
                print(f"  -> Progress save ho gaya. (Total scanned: {lesson_count})")
        except KeyboardInterrupt:
            print("\n  Roka gaya (Ctrl+C) - jo ho chuka woh save hai.")
            save_results(all_data, json_path, txt_path)

        print(f"\n{course_tag} mukammal! Files bani:\n  {json_path}\n  {txt_path}\n  {download_dir}/")

        again = input("\nKoi aur course/subject bhi scan karna hai isi session mein? (y/n): ").strip().lower()
        if again != "y":
            break

    print("\nSab ho gaya - browser band kiya ja raha hai.")
    driver.quit()


if __name__ == "__main__":
    main()