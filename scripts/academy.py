"""NucHRA Academy maintenance CLI. Run from the repository root."""
import argparse
import concurrent.futures
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from build import build, cues, generate, read, serialize
from media import ROOT, REPO, SITE, digest, inspect, thumbnail

WORK = ROOT / "build"
REVIEW = WORK / "review.json"
VIDEO = {".mp4", ".mov", ".mkv", ".webm"}
RELATED = {".srt", ".vtt", ".txt", ".md", ".png", ".jpg", ".jpeg", ".pdf", ".docx"}


def require(test, message):
    if not test:
        raise ValueError(message)


def write(path, content):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf8") as f:
        f.write(content)
    Path(f.name).replace(path)


def find_course(path, courses):
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    for part in reversed(path.parts):
        matches = [c for c in courses if norm(c["method"]) in norm(part)
                   or norm(c["tag"]) in norm(part) or part.startswith(c["id"]+"_")]
        if len(matches)==1:
            return matches[0]
    return None


def scan(args):
    source = args.input.resolve()
    require(source.is_dir(), f"Directory not found: {source}")
    courses = read("courses")
    old = {r["sha256"]:r for r in json.loads(REVIEW.read_text())} if REVIEW.exists() else {}
    seen = {v["sha256"]:v["id"] for v in read("lessons")}
    for p in sorted(source.rglob("*")):
        if p.is_symlink() or not p.is_file() or any(s.startswith(".") for s in p.relative_to(source).parts):
            continue
        if p.suffix.lower() not in VIDEO:
            if p.suffix.lower() in RELATED:
                print("Companion", p)
            continue
        try:
            info = inspect(p)
        except (StopIteration, subprocess.CalledProcessError, ValueError, KeyError) as exc:
            print("Review unreadable media", p, exc)
            continue
        sha = info["sha256"]
        if sha in seen:
            print("Duplicate", p, "=", seen[sha])
            continue
        seen[sha] = p
        c = find_course(p, courses)
        cid = c["id"] if c else ""
        key = c["sources"][0] if c and len(c["sources"])==1 else ""
        print("Review", cid or "?", p, f'{info["duration"]:.1f}s', info["width"], info["height"])
        vtt = p.with_suffix(".zh-CN.vtt")
        if not vtt.is_file():
            vtt = p.with_suffix(".vtt")
        row = dict(approved=False, path=str(p), sha256=sha, course=cid, source=key,
                   slug="", title_en="", title_zh="", summary_en="", summary_zh="",
                   subtitle=str(vtt) if vtt.is_file() else "", cover_second=None)
        if sha in old:
            row = dict(old[sha], path=str(p))
        old[sha]=row
    if not args.dry_run:
        write(REVIEW, serialize(list(old.values())))
        print("Review sheet", REVIEW)


def sync(args):
    require(REVIEW.exists(), "Run scan first")
    lessons = read("lessons")
    courses = {c["id"]:c for c in read("courses")}
    seen = {v["sha256"] for v in lessons}
    additions = []
    for item in json.loads(REVIEW.read_text(encoding="utf8")):
        if item["approved"] is not True or item["sha256"] in seen:
            continue
        p = Path(item["path"])
        require(p.suffix.lower()==".mp4" and not p.is_symlink(), "Prepare a reviewed MP4 first")
        info = inspect(p)
        require(info["sha256"]==item["sha256"], f"Changed since review: {p}")
        require(info["bytes"] < 2**31 and info["audio"], "Check size and Mandarin narration")
        c = courses[item["course"]]
        require(item["source"] in c["sources"], "Select the specific source")
        slug = item["slug"]
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*",slug)
                and not re.search(r"\d{8}|(?:^|-)(final|copy|v\d+)(?:-|$)", slug, re.I), "Use a stable English slug")
        number = 1+max([int(v["id"][3:]) for v in lessons if v["id"][:2]==c["id"]]+[0])
        require(number<100, "Allocate another course before adding lesson 100")
        ident = f'{c["id"]}-{number:02}'
        stem = f'{ident}_{c["method"]}_{slug}'
        texts = {k:item[k].strip() for k in ("title_en","title_zh","summary_en","summary_zh")}
        require(all(s and not re.search(r"[<>|\r\n]|^[-=+@]",s) for s in texts.values()),
                "Complete the plain-text titles and summaries")
        vtt = None
        if item["subtitle"]:
            vtt = Path(item["subtitle"]).read_text(encoding="utf-8-sig")
            list(cues(vtt, info["duration"]))
        v = dict(id=ident,file=stem+".mp4",source=item["source"],**texts,
                 language="zh-CN",caption="zh-CN" if vtt else None,
                 caption_method="provided" if vtt else None,**info)
        print("Add",ident,p.name,"->",v["file"])
        additions.append((item,p,vtt,v))
        lessons.append(v)
        seen.add(info["sha256"])
    if args.dry_run or not additions:
        print(len(additions),"eligible lessons")
        return
    created = []
    try:
        for item,p,vtt,v in additions:
            stem = Path(v["file"]).stem
            media = WORK/"videos"/v["file"]
            media.parent.mkdir(exist_ok=True, parents=True)
            if not media.exists():
                with media.open("xb") as out, p.open("rb") as src:
                    created.append(media)
                    shutil.copyfileobj(src,out)
            require(digest(media)==v["sha256"], "Conflicting local copy")
            cover = ROOT/"assets/thumbnails"/(stem+".jpg")
            require(not cover.exists(), "Existing thumbnail")
            created.append(cover)
            thumbnail(media,v,cover,item.get("cover_second"))
            if vtt:
                caption=ROOT/"subtitles"/(stem+".zh-CN.vtt")
                with caption.open("x",encoding="utf8") as out:
                    created.append(caption)
                    out.write(vtt)
        generate(lessons)
        write(ROOT/"metadata/lessons.json",serialize(lessons))
    except Exception:
        for p in created:
            p.unlink(missing_ok=True)
        raise
    build()


def gh(*args):
    return subprocess.check_output(["gh", *args, "-R",REPO],text=True).strip()


def upload(args):
    build(check=True)
    catalog=json.loads((ROOT/"catalog.json").read_text())
    files={}
    for p in args.input.rglob("*.mp4"):
        require(p.name not in files and not p.is_symlink(), "Ambiguous staged file")
        files[p.name]=p
    require(files,"No staged MP4s")
    require(set(files)<={v["file"] for v in catalog["videos"]}, "Uncataloged MP4 in staging")
    releases=json.loads(subprocess.check_output(["gh","api","--paginate","--slurp",f"repos/{REPO}/releases"]))
    releases={r["tag_name"]:r for page in releases for r in page}
    for c in catalog["courses"]:
        tag=c["tag"]
        subset=[v for v in catalog["videos"] if v["file"] in files and v["id"][:2]==c["id"]]
        if not subset:
            continue
        assets={a["name"]:a for a in releases.get(tag,{}).get("assets",[])}
        missing=[]
        for v in subset:
            path=files[v["file"]]
            require(digest(path)==v["sha256"],f"Local content changed: {path}")
            if any(a.get("digest")=="sha256:"+v["sha256"] and a["name"]!=path.name for a in assets.values()):
                raise ValueError("Already published under a different name: "+path.name)
            if path.name in assets:
                a=assets[path.name]
                require(a["state"]=="uploaded" and a.get("digest")=="sha256:"+v["sha256"],
                        "Remote conflict: "+path.name)
                print("Verified, skip",path.name)
            else:
                print("Upload",tag,path.name)
                missing.append(path)
        if args.dry_run or not missing:
            continue
        if tag not in releases:
            gh("release","create",tag,"--draft","--target","main","--title",c["en"]["title"],
               "--notes","NucHRA Academy · Independent AI-assisted educational material. See DISCLAIMER.md.")
            print("Created draft for review:",tag)
        for path in missing:
            gh("release","upload",tag,str(path))
        uploaded=json.loads(gh("release","view",tag,"--json","assets"))["assets"]
        check={a["name"]:a["digest"] for a in uploaded}
        for v in subset:
            require(check.get(v["file"])=="sha256:"+v["sha256"],"Remote digest mismatch")


def probe_url(url):
    """Anonymous GET with a small byte range. Do not log signed redirect URLs."""
    p=subprocess.run(["curl","-sL","--max-time","45","--retry","2","--connect-timeout","12",
                      "--range","0-511","-o","/dev/null","-w","%{http_code}",url],
                     capture_output=True,text=True)
    status=p.stdout[-3:]
    if p.returncode or status not in ("200","206"):
        return f"{status} curl={p.returncode} {url}"


def check(args):
    build(check=True)
    urls=set()
    for p in [*ROOT.glob("*.md"),*ROOT.glob("courses/*/*.md"),*ROOT.glob("transcripts/*.md"),ROOT/"metadata/REFERENCES.md"]:
        for pair in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"',p.read_text(encoding="utf8")):
            target=next(x for x in pair if x)
            if target.startswith("https://"):
                urls.add(target)
            elif not target.startswith("#"):
                require((p.parent/target).is_file(),f"{p}: missing {target}")
    catalog=json.loads((ROOT/"catalog.json").read_text())
    for v in catalog["videos"]:
        for key in ("thumbnail","subtitle","transcript"):
            if key in v:
                urls.add(SITE+v[key])
        urls.add(v["download"])
    urls.update(SITE+s for s in ("catalog.json","assets/site.js","assets/site.css","assets/coast.svg","assets/mark.svg"))
    print("Local checks passed;",len(urls),"public URLs")
    if args.online:
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            failures=[msg for msg in pool.map(probe_url,sorted(urls)) if msg]
        if failures:
            raise SystemExit("\n".join(failures))
        print("Online checks passed")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(required=True)
    for command,func in (("scan",scan),("sync",sync),("upload",upload),("check",check),("build",lambda a:build(a.dry_run))):
        sub=cmds.add_parser(command)
        sub.set_defaults(run=func)
        if command=="scan":
            sub.add_argument("input",type=Path)
        if command=="upload":
            sub.add_argument("--input",type=Path,default=WORK/"videos")
        if command=="check":
            sub.add_argument("--online",action="store_true")
        else:
            sub.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    args.run(args)


if __name__=="__main__":
    main()
