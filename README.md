# vu-work — Virtual University subject packs

Lecture/dataset packs for Virtual University (VU) subjects, published as **GitHub Releases**.
Everything is split into zip parts that are safe to download individually.

> 📦 **All downloads: [Releases page](https://github.com/stu-vu/vu-work/releases)**

---

## Available packs

| Subject | Title | Content | Coverage | Size | Release |
|---|---|---|---|---|---|
| **CS614** | Data Warehousing | audio + 16 frames per lecture (+ transcripts on YouTube set) | 43/45 (archive) · 25/45 (YouTube) | ~3.3 GB | [`vu-cs614-pack`](https://github.com/stu-vu/vu-work/releases/tag/vu-cs614-pack) |
| **MGT610** | Business Ethics | audio + frames + transcript/SRT/VTT | 15 parts | ~0.8 GB | [`vu-mgt610-mgt611-pack`](https://github.com/stu-vu/vu-work/releases/tag/vu-mgt610-mgt611-pack) |
| **MGT611** | Business & Labour Law | audio + frames + transcript/SRT/VTT + all-transcripts zip | 14 parts | ~0.9 GB | [`vu-mgt610-mgt611-pack`](https://github.com/stu-vu/vu-work/releases/tag/vu-mgt610-mgt611-pack) |
| **MGT613** | Production / Operations Mgmt | audio + frames + transcript/SRT/VTT | **45/45 ✅** | ~2.1 GB | [`vu-mgt613-pack`](https://github.com/stu-vu/vu-work/releases/tag/vu-mgt613-pack) |
| **SOC101** | Introduction to Sociology | 218 videos + OCR screen text of every video | **218/218 ✅** | ~2.2 GB | [`vu-soc101-course`](https://github.com/stu-vu/vu-work/releases/tag/vu-soc101-course) |

### Mid-term preparation pack

| Subject | Content | Files | Size | Release |
|---|---|---|---|---|
| **MGT610 / MGT611 / MGT613 / SOC101** | solved MCQs, past papers, important points — each video with transcripts (English / Roman Urdu / Urdu script / Hindi ASR) + on-screen OCR | 3,707 | 9.58 GB (5 parts) | [`vu-mids-prep`](https://github.com/stu-vu/vu-work/releases/tag/vu-mids-prep) |

> 💡 For mid prep you may only need **`yt-mids-prep_TRANSCRIPTS_AND_OCR_ONLY.zip` (4.1 MB)** —
> all 700 transcripts/OCR text files without the 9.58 GB of video.

---

## What is inside a lecture pack

Each lecture is packed with everything needed to study without watching the video:

| File | Contents |
|---|---|
| `<SUBJ>_Lxx_audio.m4a` | lecture audio |
| `<SUBJ>_Lxx_f01.jpg` … | screen frames/images shown in the video |
| `<SUBJ>_Lxx_transcript.txt` | full text transcript |
| `<SUBJ>_Lxx_subtitles.srt` / `_caps.vtt` | subtitle files |
| `_MANIFEST_<zipname>.txt` | exact file list of the zip |

Handy extras that skip the big downloads:

- `MGT611_all_transcripts.zip` — every MGT611 transcript, 0.6 MB
- `MGT613_all_transcripts.zip` — 42 MGT613 transcripts, 2.9 MB
- `SOC101_ALL_SCREEN_TEXT.txt` — all on-screen text of the 218-video course, 257 KB
- `CS614_INDEX.txt` / `VU_STATUS.txt` — pack index and full status sheet
- `yt-mids-prep_TRANSCRIPTS_AND_OCR_ONLY.zip` — every mid-prep transcript + OCR text, 4.1 MB

---

## Download & verify

### Just get the files
Open a release and click the parts you need, or grab them all with `curl`:

```bash
# example: every CS614 part
BASE=https://github.com/stu-vu/vu-work/releases/download/vu-cs614-pack
for n in 01 02 03 04 05 06 07 08 09 10 11; do
  curl -LO "$BASE/CS614arch_part${n}_"*.zip   # glob per part, or list them explicitly
done
```

### Check integrity
Every release ships a `SHA256SUMS_*.txt`. Put it next to the zips and run:

```bash
sha256sum -c SHA256SUMS_CS614.txt      # Linux
shasum -a 256 -c SHA256SUMS_CS614.txt  # macOS
```

All packs were tested with `unzip -t` before publishing (93/93 valid, 0 corrupt).

---

## Rebuilding the oversized zips

GitHub caps a single release asset at **2 GiB**, so two archives are published in parts.

### SOC101.zip (2.29 GB → 2 parts)

```bash
cat SOC101_part01_of_02.zip SOC101_part02_of_02.zip > SOC101.zip        # Linux/macOS
cmd /c copy /b SOC101_part01_of_02.zip+SOC101_part02_of_02.zip SOC101.zip   # Windows
```

Result is byte-identical to the original:
SHA-256 `13d385419c253f3d650e4431b706fab0`.

### yt-mids-prep_ALL.zip (9.58 GB → 5 parts)

```bash
cat yt-mids-prep_ALL_part0{1,2,3,4,5}_of_05.zip > yt-mids-prep_ALL.zip
```

Expected size **9,581,877,507 bytes**, MD5 `0df444f6483e5aa385f72c46eba92300`.

---

## Source notes

- **CS614** has two independent sets: an Internet Archive mirror of an older semester
  (Dr. Ahsan Abdullah, ~55 min per lecture, 43/45, missing L04 & L09) and the official VU
  YouTube channel set with auto-captions (25/45). Original archive videos:
  `https://archive.org/download/CS614LectureNN/CS614_LectureNN.MP4` (NN = 01..45).
- **MGT610 / MGT611 / MGT613** come from the official VU YouTube channel with auto-generated
  captions, hence the per-lecture transcript/SRT/VTT files.
- **SOC101** covers all 218 videos of the course plus OCR text extraction of the frames.

Lecture material is the property of Virtual University of Pakistan and is mirrored here for
personal study only.

---

## Scripts in this repo

| File | Purpose |
|---|---|
| `vulms_lec_links_fetcher.py` | fetch lecture links from VULMS |
| `ppt-fetcher.py` | download PPT/handout files |
