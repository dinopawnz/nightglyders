"""Meshy helper. The API key comes ONLY from the MESHY_KEY environment variable (never written to disk).
  meshy.py balance
  meshy.py concepts concepts.json            -> text-to-image for every entry, saves meshy/concepts/<name>.png + ids.json
  meshy.py models concepts.json name1,name2  -> image-to-3D from those concept tasks, saves meshy/models/<name>.glb
"""
import os, sys, json, time, urllib.request, urllib.error, concurrent.futures as cf

KEY = os.environ["MESHY_KEY"]
API = "https://api.meshy.ai/openapi"
ROOT = "/home/claude/ng/meshy/"
os.makedirs(ROOT + "concepts", exist_ok=True); os.makedirs(ROOT + "models", exist_ok=True)
IDS = ROOT + "ids.json"
ids = json.load(open(IDS)) if os.path.exists(IDS) else {}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code == 429:
                time.sleep(10 * (attempt + 1)); continue
            raise RuntimeError(f"{e.code} {msg}")
        except Exception as e:
            time.sleep(5); last = e
    raise RuntimeError(str(last))


def wait(kind, tid, label):
    while True:
        t = call("GET", f"/v1/{kind}/{tid}")
        st = t.get("status")
        if st in ("SUCCEEDED", "FAILED", "CANCELED"):
            print(f"  {label}: {st} credits={t.get('consumed_credits')}", (t.get("task_error") or {}).get("message", "") if st != "SUCCEEDED" else "", flush=True)
            return t
        time.sleep(8)


def fetch(url, path):
    urllib.request.urlretrieve(url, path)


def save():
    json.dump(ids, open(IDS, "w"), indent=1)


STYLE = ("Original fantasy game asset concept art for a 3D model, single isolated object centered and fully in frame, three-quarter view, "
         "plain dark grey background, no ground, no text. Night-forest world of bioluminescence: deep indigo and violet bark and wood, "
         "glowing cyan and soft magenta bioluminescent veins and moss, warm amber accents, stylized-realistic hand-painted textures, "
         "highly detailed, majestic, cohesive palette of navy blue, teal, purple and pink.")


def concept(name, spec):
    if ids.get(name, {}).get("img"):
        return
    body = {"ai_model": spec.get("img_model", "nano-banana"), "prompt": spec["prompt"] + " " + STYLE, "aspect_ratio": spec.get("aspect", "1:1"),
            "remove_background": True}
    r = call("POST", "/v1/text-to-image", body)
    t = wait("text-to-image", r["result"], name + " concept")
    if t["status"] == "SUCCEEDED":
        fetch(t["image_urls"][0], ROOT + f"concepts/{name}.png")
        ids[name] = {"img": t["id"]}; save()


def model(name, spec):
    if ids.get(name, {}).get("model"):
        return
    body = {"input_task_id": ids[name]["img"], "ai_model": "latest", "should_remesh": True, "topology": "triangle",
            "target_polycount": spec.get("poly", 60000), "should_texture": True, "enable_pbr": True, "texture_resolution": spec.get("tex", "4k"),
            "texture_prompt": spec.get("texture", ""), "target_formats": ["glb"], "image_enhancement": True}
    if not body["texture_prompt"]:
        del body["texture_prompt"]
    r = call("POST", "/v1/image-to-3d", body)
    t = wait("image-to-3d", r["result"], name + " model")
    if t["status"] == "SUCCEEDED":
        fetch(t["model_urls"]["glb"], ROOT + f"models/{name}.glb")
        if t.get("thumbnail_url"):
            fetch(t["thumbnail_url"], ROOT + f"models/{name}_thumb.png")
        ids[name]["model"] = t["id"]; save()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "balance":
        print(call("GET", "/v1/balance"))
    else:
        specs = json.load(open(sys.argv[2]))
        names = sys.argv[3].split(",") if len(sys.argv) > 3 else list(specs)
        fn = concept if cmd == "concepts" else model
        with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PAR", "5"))) as ex:
            futs = {ex.submit(fn, n, specs[n]): n for n in names}
            for f in cf.as_completed(futs):
                try:
                    f.result()
                except Exception as e:
                    print("ERROR", futs[f], e, flush=True)
        print(call("GET", "/v1/balance"))
