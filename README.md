# Field Sport – Wear OS watch face (Galaxy Watch 6 Classic)

An original rugged sport-style digital face (dark dotted dial, olive accents, bezel gauges) built with Google's Watch Face Format v2
(the format Samsung and Google require for new Wear OS faces). Needs Wear OS 5 or later.
The Galaxy Watch 6 Classic gets this with One UI Watch 6 and later.

## What you can customise on the watch
Long-press the face, then tap **Customise**:


| Setting | Options |
|---|---|
| Theme | Stealth (default), Ash, Deep red, Red line, Gunmetal + Maroon, Smoke + Wine. Each sets the digits, bars/labels and dial colour together |
| Second time zone | 13 cities (DST automatic); city name + time shown under the date |
| Date style | SAT 05 / SAT 05 DEC / 05 DEC |
| Always-on colour | Deep grey (default), Darker grey, Deep red |
| Seconds gauge | On / Off |
| Info line | Weather / Heart rate + steps / Hidden |
| Built-in data (always on) | Watch battery % (top), step count (under the time), unread notifications (bottom) |
| 2 data slots | Left of city and under the time. Assign them in Customise > Complications, e.g. Sunrise/Sunset and Alarm |

Bezel gauges: left arc = steps towards your goal, right arc = watch battery. The thin bar under the date fills through the day.
Always-on display: only a small, dim time and the second time zone are shown. It moves to a new spot every minute (25 positions) to protect the screen from burn-in. Turn on Always On Display in the watch's Display settings.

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
