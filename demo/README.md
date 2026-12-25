# demo

A ready-to-run demonstration of the working system: the FastAPI backend with the trained YOLO model, a web
version of the app that follows the Figma prototype, demo guidance for the machines the model knows, and sample
test photos. It runs on one laptop; a phone on the same Wi-Fi can use its camera.

The web page shows the backend and the model working end to end. The mobile app itself is built in React Native
(`mobile/`, Kuat); it calls the same API.

## 1. One-time setup

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchvision==0.21.0
.venv/bin/pip install ultralytics==8.3.75
```

The demo also needs the trained model and the prepared test photos from `training/README.md`, by default in
`~/equipscan-data/runs/yolo_seed2/weights/best.pt` and `~/equipscan-data/prepared/gym6/test/`. Other places can
be given with `EQUIPSCAN_MODEL` and `EQUIPSCAN_DEMO_PHOTOS`.

## 2. Start

```bash
demo/run_demo.sh
```

It prints the addresses and a fresh admin password:

```
  On this computer:   http://localhost:8000/
  On a phone (Wi-Fi): http://192.168.x.x:8000/
  API docs and admin: http://localhost:8000/docs
  Admin login:        demo / <password>
```

The demo database (`data/demo.db`) is rebuilt at every start from `demo/demo_seed.json`, so anything changed
during a demo is reset. Stop with Ctrl+C.

If the phone cannot open the page, check that both devices are on the same Wi-Fi network and that the firewall
allows port 8000. Some university and guest networks block devices from reaching each other; a phone hotspot
from the laptop's phone works instead.

## 3. What to show, about five minutes

1. **Recognition.** On the laptop, press a sample photo such as *Leg press 1*, or take a photo with the phone.
   The sheet shows the machine name, the confidence and the server time, as in prototype screen 3.
2. **Guidance.** Press *See how to use it*: muscles, setup, technique steps, the *Avoid* box, the starting range,
   the not-medical-advice notice and the source (screen 4, FR5 to FR10).
3. **Cardio machine.** *Treadmill 1* shows minutes instead of sets and reps.
4. **Unknown answer.** *Not a machine (plain image)* gives *Machine not recognised* with tips (screen 9, FR4).
   The best guess is shown below the buttons with its confidence, which is under the 0.7 threshold.
5. **Pick from list.** Opens the list of machines from the database (`GET /machines`).
6. **Admin and the API.** Open `/docs`, press *Authorize*, log in with the printed password. Edit a machine with
   `PUT /admin/machines/{id}` (for example change a technique step), scan the same machine again: the change is
   there without a restart (FR13). Try writing *"use 20 kg"* in a step: it is refused (FR10).
7. **Tests.** `.venv/bin/python -m pytest` runs the 63 backend tests in about 25 seconds.

Numbers to mention: 93.98% accuracy of this model on the 216 held-out test photos of the public dataset; with the
0.7 threshold, 94.4% of photos are answered and 96.6% of those answers are right (`training/results/`); about
15 ms per request on the laptop CPU. The backend gives exactly the same predictions as the offline evaluation.

## Be clear about

- **The guidance is demo content.** `demo_seed.json` was written for this demonstration and is not checked
  against sources or by a trainer (NFR7, README 9.3); each card says so under *Sources*. The real entries are
  content work still to be done.
- **The model knows 6 machines** of a public web dataset (bench press, bicycle, leg press, pec deck, rowing,
  treadmill), not the planned list of about 12. Lat pulldown has guidance but the model cannot recognise it.
- **The sample photos are from the held-out test split**, never used in training, but they come from the same
  web source as the training photos. Photos taken in a real gym are likely to be recognised less often; that test
  set is still to be collected (README 9.1).
- A photo of something else entirely can still get a confident wrong name; the threshold catches unclear photos,
  not all objects outside the list.
