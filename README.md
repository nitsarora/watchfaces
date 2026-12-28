# Field Sport – Wear OS watch face (Galaxy Watch 6 Classic)

An original rugged sport-style digital face (dark dotted dial, olive accents, bezel gauges) built with Google's Watch Face Format v2
(the format Samsung and Google require for new Wear OS faces). Needs Wear OS 5 or later.
The Galaxy Watch 6 Classic gets this with One UI Watch 6 and later.

## What you can customise on the watch
Long-press the face, then tap **Customise**:


| Setting | Options |
|---|---|
| Theme | Stealth (default), Ash, Deep red, Red line, Gunmetal + Maroon, Smoke + Wine, Neon LCD, Pale LCD, Amber LCD, Ice blue, Military olive, Desert sand, White + signal red, Cyan LCD, Grey + tactical orange, Night vision |
| Second time zone | 13 cities (DST automatic); city name + time shown under the date |
| Date style | SAT 05 / SAT 05 DEC / 05 DEC |
| Background | Dots / Solid dim / Honeycomb / Carbon weave (tinted to match the theme) |
| Preview always-on on screen | Off / On: shows the chosen always-on design on the normal screen so you can see it live while choosing. Turn it off when done |
| Always-on design | 17 complete designs (style and colour together, each with a picture): Digital, Digital + 2nd zone, Red digital (+ zone), Fine rounded, Fine Swiss, Bold Swiss, Pill, Pill + digital (+ zone), Bold Swiss + digital, Fine + digital + zone, Shapes, Shapes + digital, Shapes + Bold Swiss, two that change colour every minute, Gold Bold Swiss + digital + zone with minute markers, Luminous in classic green, vintage cream, soft white and lime, and Luminous 3D (raised numerals, embossed hands with shadows) in the same four colours |
| Seconds marker | Red dot / Red tick / Off, moving round the edge every second |
| Built-in data (always on) | Watch battery % (top), step count (under the time), unread notifications (bottom) |
| 4 data slots | Left of city, under the time (middle and right), and the wide line below (e.g. weather). Assign them on the watch: Customise > Complications |

Always-on display: everything but the clock is hidden. The digital style moves to a new spot each minute; the analog styles show their markers only on alternate minutes, to protect the screen from burn-in. Turn on Always On Display in the watch's Display settings.

## Easiest way to install (no coding)

### Step 1: Build the APK for free with GitHub
1. Create a free GitHub account, then create a new repository.
2. Upload every file from this folder, including the hidden `.github` folder. Dragging the folder onto the repo page in a desktop browser works.
3. Open the **Actions** tab. The *Build watch face APK* job runs automatically and takes about 3 minutes.
4. Open the finished run and download **FieldSport-apk**. Unzip it to get `watchface-release.apk`.

Alternatively, open this folder in **Android Studio** and choose *Build → Build APK(s)*.

### Step 2: Put it on the watch
1. On the watch, go to Settings → About watch → Software information. Tap **Software version** 5 times to turn on Developer options.
2. Go to Settings → Developer options. Turn on **ADB debugging** and **Wireless debugging**.
3. On your Android phone, install **Wear Installer 2** or **Bugjaeger** from the Play Store. Use one of these apps to send the APK to the watch over Wi-Fi. The watch and phone must be on the same Wi-Fi network.
   From a PC instead: `adb connect <watch-ip>:<port>` then `adb install watchface-release.apk`
4. Long-press the current watch face, swipe to the end, tap **+ Add**, and choose **Field Sport**.

## Changing the design
`tools/make_font.py` rebuilds the bold segment font (change `T` for thicker/thinner segments). `tools/generate.py` regenerates `watchface.xml`, the background, and the previews. Edit its colour, zone or slot lists, then run:

    python3 tools/make_font.py watchface/src/main/res/font/segment_font.ttf
    python3 tools/generate.py .

## Credits
- `segment_font.ttf`: original bold 7-segment font with mitred corners, made for this project.
- Fonts: Inter Display (SemiBold, Medium, Light) by Rasmus Andersson, SIL Open Font Licence.
- Luminous always-on numerals: Varela Round (SIL Open Font Licence), tools/fonts/VarelaRound-Regular.ttf.
