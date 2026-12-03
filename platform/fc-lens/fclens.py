#!/usr/bin/env python3
"""Push STEP files to an fc-lens (Ondsel Lens, github.com/FreeCAD/Ondsel-Server) instance, the way its web upload
dialog does. Plain python 3, no packages.

  fclens.py push <name> <file.step> -m "<message>"   first push of a name: a new file + model in the workspace's
                                                     root; later pushes: the file's next revision (the old ones stay
                                                     in its version list) and the model shows the new one
  fclens.py list                                     the names this state file knows, with their model URLs

Inputs (flags, or the environment):
  --url      FC_LENS_URL            the backend API, e.g. http://localhost:3030
  --web      FC_LENS_WEB            the web app, for the printed links (default: the API URL with port 3000)
  --email    FC_LENS_EMAIL          the account to push as
  --password-file FC_LENS_PASSWORD_FILE   a file holding its password (never a flag value: it would be in ps)
  --state    FC_LENS_STATE          a JSON file mapping each name to its file and model ids on this instance

Prints "fc-lens: OK ..." on success.
"""
import argparse, json, os, sys, time, uuid, urllib.request, urllib.error


def multipart(field, filename, data, boundary=None):
    """(body, content type) of a multipart/form-data body with one file field"""
    b = boundary or uuid.uuid4().hex
    head = (f'--{b}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n").encode()
    return head + data + f"\r\n--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


class Lens:
    def __init__(self, url, email, password, opener=None):
        self.url, self.open = url.rstrip("/"), opener or (lambda req: urllib.request.urlopen(req))
        self.tok = self.call("POST", "/authentication", {"strategy": "local", "email": email, "password": password})["accessToken"]

    def call(self, method, path, body=None, raw=None, ctype="application/json"):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.url + path, data=data, method=method)
        if data is not None: req.add_header("Content-Type", ctype)
        if getattr(self, "tok", None): req.add_header("Authorization", self.tok)
        try:
            with self.open(req) as r: return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise SystemExit(f"fc-lens: {method} {path}: HTTP {e.code} {e.read()[:300]!r}")

    def upload(self, path):
        """the file into the instance's store under a fresh unique name (what a file version points to)"""
        name = f"{uuid.uuid4()}.{path.rsplit('.', 1)[-1].lower()}"
        with open(path, "rb") as f: body, ct = multipart("file", name, f.read())
        self.call("POST", "/upload", raw=body, ctype=ct)
        return name

    def wait(self, model_id, timeout=600, step=5):
        t0 = time.time()
        while True:
            m = self.call("GET", f"/models/{model_id}")
            if m.get("isObjGenerated") or m.get("errorMsg") or time.time() - t0 > timeout: return m
            time.sleep(step)

    def push(self, state, name, path, message):
        uf = self.upload(path)
        if name not in state:
            ws = self.call("GET", "/workspaces")["data"][0]
            d = ws["rootDirectory"]
            fo = self.call("POST", "/file", {
                "directory": {"_id": d["_id"], "name": d["name"]},
                "workspace": {k: ws[k] for k in ("_id", "name", "refName", "open") if k in ws},
                "shouldCommitNewVersion": True, "custFileName": lens_name(name, path),
                "version": {"uniqueFileName": uf, "message": message}})
            mo = self.call("POST", "/models", {"fileId": fo["_id"], "createSystemGeneratedShareLink": False,
                                               "shouldStartObjGeneration": True})
            state[name] = {"file": fo["_id"], "model": mo["_id"], "revisions": 1}
        else:
            s = state[name]
            fo = self.call("PATCH", f"/file/{s['file']}", {"shouldCommitNewVersion": True,
                                                           "version": {"uniqueFileName": uf, "message": message}})
            self.call("PATCH", f"/models/{s['model']}", {"shouldStartObjGeneration": True})
            s["revisions"] = len(fo.get("versions", [])) or s.get("revisions", 0) + 1
        return state[name]


def lens_name(name, path):
    """the file's name in Lens: the set's name, not the local file's (Lens refuses two files of one name in a
    directory, and a local file name like docks-1-2-lite87.step would pin the first revision's name forever)"""
    return f"{name}.{path.rsplit('.', 1)[-1].lower()}"


def web_url(api):
    """the web app's address from the API's (Lens's compose default: API on 3030, web app on 3000)"""
    return api.rstrip("/").replace(":3030", ":3000")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["push", "list"])
    ap.add_argument("name", nargs="?"); ap.add_argument("file", nargs="?")
    ap.add_argument("-m", "--message", default="")
    env = os.environ.get
    ap.add_argument("--url", default=env("FC_LENS_URL")); ap.add_argument("--web", default=env("FC_LENS_WEB"))
    ap.add_argument("--email", default=env("FC_LENS_EMAIL"))
    ap.add_argument("--password-file", default=env("FC_LENS_PASSWORD_FILE"))
    ap.add_argument("--state", default=env("FC_LENS_STATE"))
    a = ap.parse_args(argv)
    if not a.state: ap.error("--state (or FC_LENS_STATE) is required")
    state = json.load(open(a.state)) if os.path.exists(a.state) else {}
    web = a.web or (web_url(a.url) if a.url else "")
    if a.cmd == "list":
        for n, s in sorted(state.items()): print(f"{n}: {web}/model/{s['model']} ({s.get('revisions', '?')} revisions)")
        print(f"fc-lens: OK {len(state)} names"); return 0
    if not (a.name and a.file and a.message): ap.error("push needs <name> <file> -m <message>")
    for k in ("url", "email", "password_file"):
        if not getattr(a, k): ap.error(f"--{k.replace('_', '-')} (or FC_LENS_{k.upper()}) is required")
    lens = Lens(a.url, a.email, open(a.password_file).read().strip())
    s = lens.push(state, a.name, a.file, a.message)
    tmp = a.state + ".new"
    with open(tmp, "w") as f: json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, a.state)
    m = lens.wait(s["model"])
    if m.get("errorMsg"): raise SystemExit(f"fc-lens: the model failed: {m['errorMsg']}")
    print(f"fc-lens: OK {a.name} revision {s['revisions']}: {web}/model/{s['model']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
