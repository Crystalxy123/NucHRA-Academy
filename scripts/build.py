"""Build reproducible bilingual course pages, the web catalog and citation exports."""
import csv
import io
import json
import re
from pathlib import Path
from media import ROOT, GITHUB, SITE


def serialize(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def read(name):
    return json.loads((ROOT / "metadata" / (name + ".json")).read_text(encoding="utf8"))


def duration(seconds):
    return "%d:%02d" % divmod(round(seconds), 60)


def label(ref):
    return ref["number"] or ref["accession"]


def cite(ref):
    return ("; ".join(ref["authors"]) + f' ({ref["year"]}). {ref["title"]}. '
            + (ref["number"] or ref["kind"]) + '. ' + ref["organization"]
            + '. ADAMS ' + ref["accession"] + '.')


def bib(key, ref):
    fields = dict(author=" and ".join(ref["authors"]).replace("Katya L. Le Blanc", "Le Blanc, Katya L.")
                  .replace("J. DeJesus Segarra", "DeJesus Segarra, J.")
                  .replace("Jonathan DeJesus Segarra", "DeJesus Segarra, Jonathan"),
                  title="{"+ref["title"]+"}", year=ref["year"], url=ref["pdf"],
                  note="ADAMS "+ref["accession"])
    if ref["number"]:
        kind = "techreport"
        fields.update(number=ref["number"], institution=ref["organization"])
    else:
        kind = "misc"
        fields["howpublished"] = "Technical paper archived by the U.S. Nuclear Regulatory Commission"
    return "@"+kind+"{"+key+",\n"+",\n".join("  "+k+" = {"+str(v)+"}" for k, v in fields.items())+"\n}\n"


def cues(text, seconds):
    def time(s):
        h, m, rest = s.split(":")
        return int(h)*3600 + int(m)*60 + float(rest)
    blocks = re.split(r"\n\s*\n", text.strip())
    if not blocks.pop(0).startswith("WEBVTT") or not blocks:
        raise ValueError("Missing WebVTT header or cues")
    prev = 0
    for block in blocks:
        ts, line = block.split("\n", 1)
        start, end = ts.split(" --> ")
        if not (prev <= time(start) < time(end) <= seconds + 0.05 and line.strip()):
            raise ValueError(f"Overlapping, empty or out-of-range cue at {ts}")
        prev = time(end)
        yield start, line.replace("\n", " ")


def reference(ref):
    links = f'[NRC]({ref["web"]}) · [PDF]({ref["pdf"]}) · [ADAMS]({ref["adams"]})'
    if ref.get("package"):
        links += ' · [ML24358A046]('+ref["package"]+')'
    return f'**{label(ref)}**<br>\n{cite(ref)}<br>\n{links}'


def make_pages(catalog, out, zh):
    lang = "zh" if zh else "en"
    def t(en, cn):
        return cn if zh else en
    home = t("README.md", "README_CN.md")
    other = t("README_CN.md", "README.md")
    switch = f'[{t("简体中文", "English")}]({other})'
    courses, refs, videos = (catalog[k] for k in ("courses", "sources", "videos"))
    site = SITE + ("?lang=zh" if zh else "")
    def course_path(c):
        return "courses/"+c["folder"]+"/"+home
    def link(c):
        return f'[{c["id"]} · {c[lang]["title"]}]({course_path(c)})'
    notice = t("Mandarin narration · Simplified Chinese on screen. VTT captions and reading copies marked OCR are derived from the screen, with approximate timings. Check them against the video.",
               "普通话配音，画面内为简体中文。标有 OCR 的 VTT 字幕和阅读稿根据画面识别，时间轴近似，请对照原片核实。")
    disclaimer = t("Independent, AI-assisted education. Fictional cases and illustrative numbers. No NRC endorsement or operating guidance. For technical claims, consult the cited reports. No blanket license is granted.",
                   "独立维护，AI 辅助制作。虚构情景与示例数据仅供交流学习，不代表美国核管会立场，不构成运行指导。技术内容请以原始文献为准。本项目未统一授予开放许可。")
    def card(v, prefix):
        pic = f'<img src="{prefix}{v["thumbnail"]}" width="150" alt="{v["id"]}">'
        title = v["title_"+lang]
        links = f'[MP4 · {v["bytes"]/1e6:.1f} MB]({v["download"]})'
        if v.get("subtitle"):
            links += f' · [VTT]({prefix}{v["subtitle"]}) · [{t("Read","阅读稿")}]({prefix}{v["transcript"]})'
            if v["caption_method"] == "screen-ocr":
                links += " · OCR"
        return (f'| {pic} | **{v["id"]} · {title}** · {duration(v["duration"])}'
                f'<br>{v["summary_"+lang]}<br>{links} |')
    table = t("| Frame | Lesson and files |\n|---|---|","| 画面 | 课程与文件 |\n|---|---|")
    total = sum(v["duration"] for v in videos)
    intro = t("A parcel misses the ferry. Did someone overlook a label, misread the schedule or expect a colleague to take it? **Island Post Office** uses short fictional cases to introduce human reliability analysis (HRA), nuclear human factors and cognitive engineering.",
              "一件包裹没赶上船。是没看见加急标记、看错了航班，还是两个人都以为对方会送？《海岛邮局》从简短的虚构案例出发，介绍核电人因可靠性分析（HRA）、人因工程和认知工程。")
    lines = [f'[![NucHRA Academy](assets/banner.svg)]({site})',
             '# '+t("NucHRA Academy","核电人因可靠性开放课堂 · NucHRA Academy"),
             switch+f' · **[{t("Browse and search", "进入课程网站")}]({site})** · [JSON](catalog.json) · [CSV](metadata/videos.csv) · [BibTeX](metadata/references.bib)',
             intro, f'**{len(courses)} {t("courses", "个专题")} · {len(videos)} {t("videos", "集")} · {duration(total)}**<br>\n'+notice,
             '**Xingyu Xiao（萧星宇）** · Tsinghua University',
             '## '+t('Learning path','推荐学习路线'),
             t('Begin with cognition and the general method. Compare the two applications, then examine the data and dependencies behind an estimate.',
               '从认知基础和通用方法入门，比较两种应用，再追溯估计所需的数据与依赖关系。'),
             t('| Course | Lessons | Time | Release |','| 专题 | 集数 | 时长 | 下载 |')+'\n|---|---:|---:|---|']
    rows, index = [], []
    for j, course in enumerate(courses):
        c = course[lang]
        lessons = [v for v in videos if v["id"][:2]==course["id"]]
        rel = course["release"]
        rows.append(f'| {link(course)} | {len(lessons)} | {duration(sum(v["duration"] for v in lessons))} | [{course["tag"]}]({rel}) |')
        path = course_path(course)
        page = [f'[← {t("All courses", "全部专题")}](../../{home}) · {switch} · [Release]({rel})',
                '# '+course["id"]+' · '+c["title"], '**'+c["question"]+'**', c["intro"],
                '## '+t("Learning objectives","学习目标"), "\n".join("- "+g for g in c["goals"]),
                '**'+t("Key terms","关键术语")+'** · '+" · ".join(c["terms"]), notice]
        for key in course["sources"]:
            ref = refs[key]
            group = [v for v in lessons if v["source"]==key]
            if not group:
                continue
            page += ["## "+label(ref)+" · "+t("Lessons","课程"), table+"\n"+"\n".join(card(v,"../../") for v in group)]
            index.append(f'| [{label(ref)}]({ref["web"]}) | [{ref["accession"]}]({ref["pdf"]}) | [{group[0]["id"]} – {group[-1]["id"]}]({path}) |')
        page += ["## "+t("Primary literature","原始文献")]+[reference(refs[k]) for k in course["sources"]]
        if "paper" in course["sources"]:
            page.append(t("ML22070A148 is an NRC technical paper released through ADAMS in 2022. Conference venue and proceedings publisher remain unverified. RIL 2025-01 documents the database. RIL 2025-02 is a separate verification handbook. RIL stands for Research Information Letter.",
                          "ML22070A148 为 ADAMS 于 2022 年公开的技术论文，会议及论文集出版机构待核实。RIL 2025-01 是数据库报告，RIL 2025-02 是独立的核查手册。RIL 指研究信息函。"))
        nxt = courses[j+1] if j+1<len(courses) else next((a for a in courses if a["id"]=="05"), courses[0])
        page += [t("Next reading","延伸学习")+" → "+link(nxt).replace("](courses/","](../../courses/"),
                 disclaimer+f' [↗](../../DISCLAIMER.md)']
        out[path] = "\n\n".join(page)+"\n"
    lines[-1]+="\n"+"\n".join(rows)
    lines += ['## '+t('Start with one lesson per course','每个专题先看一集'),
              table+"\n"+"\n".join(card(next(v for v in videos if v["id"][:2]==c["id"]), "") for c in courses),
              '## '+t('NRC source index','NRC 文献索引'),
              t('| Publication | ADAMS PDF | Lessons |','| 文献 | ADAMS 正文 | 课程 |')+'\n|---|---|---|\n'+"\n".join(index),
              '[NUREG · RIL · Technical paper](metadata/REFERENCES.md) · [SHA-256](metadata/SHA256SUMS)',
              '## '+t("Citation and contributions","引用与贡献"),
              f'Xiao, Xingyu. *NucHRA Academy*. {GITHUB}. '+t("Include the lesson ID, timestamp and commit or access date. Cite the underlying source separately.","请附集号、时间点、提交版本或访问日期，另引原始文献。"),
              '[CITATION.cff](CITATION.cff) · [Contributing / 参与维护](CONTRIBUTING.md) · [Changelog / 更新记录](CHANGELOG.md)',
              disclaimer+' [Disclaimer / 声明](DISCLAIMER.md)']
    out[home]="\n\n".join(lines)+"\n"


def generate(lessons=None):
    lessons = read("lessons") if lessons is None else lessons
    courses, refs = read("courses"), read("sources")
    if not lessons:
        raise ValueError("No lessons")
    for field in ("id","file","sha256"):
        if len({v[field] for v in lessons}) != len(lessons):
            raise ValueError("Duplicate "+field)
    courses = [dict(c, release=GITHUB+"/releases/tag/"+c["tag"]) for c in courses
               if any(v["id"][:2]==c["id"] for v in lessons)]
    out = {}
    videos = []
    for item in sorted(lessons, key=lambda v:v["id"]):
        c = next(c for c in courses if c["id"]==item["id"][:2])
        name = item["file"]
        if (not re.fullmatch(r"\d\d-\d\d_[A-Za-z0-9-]+_[A-Za-z0-9-]+\.mp4",name)
                or not name.startswith(item["id"]+"_"+c["method"]+"_")
                or item["source"] not in c["sources"] or item["bytes"]>=2**31):
            raise ValueError(name)
        stem = name[:-4]
        cover = "assets/thumbnails/"+stem+".jpg"
        if not (ROOT/cover).read_bytes().startswith(b"\xff\xd8"):
            raise ValueError(cover)
        v = dict(item, thumbnail=cover, download=GITHUB+"/releases/download/"+c["tag"]+"/"+name)
        if v["caption"]:
            v["subtitle"] = f'subtitles/{stem}.{v["caption"]}.vtt'
            v["transcript"] = f'transcripts/{stem}.{v["caption"]}.md'
            content = (ROOT/v["subtitle"]).read_text(encoding="utf8")
            parts = [f'# {v["id"]} · {v["title_zh"]}',f'[{v["title_en"]}]({v["download"]}) · [VTT](../{v["subtitle"]}) · [课程](../courses/{c["folder"]}/README_CN.md)']
            if v["caption_method"]=="screen-ocr":
                parts.append("画面字幕识别稿，时间点为近似值。请以视频为准。 / Approximate on-screen caption transcript (OCR).")
            parts.extend(f'`{ts[3:8]}` {line}' for ts,line in cues(content,v["duration"]))
            out[v["transcript"]]="\n\n".join(parts)+"\n"
        videos.append(v)
    catalog = dict(schema=1, project="NucHRA Academy", courses=courses, sources=refs, videos=videos)
    out["catalog.json"] = serialize(catalog)
    out["metadata/videos.json"] = serialize(videos)
    out["metadata/SHA256SUMS"] = "".join(v["sha256"]+"  "+v["file"]+"\n" for v in videos)
    buf = io.StringIO()
    writer = csv.DictWriter(buf,fieldnames=list(dict.fromkeys(k for v in videos for k in v)),lineterminator="\n")
    writer.writeheader()
    for v in videos:
        writer.writerow(dict(v,audio=json.dumps(v["audio"])))
    out["metadata/videos.csv"] = buf.getvalue()
    out["metadata/references.bib"] = "\n".join(bib(k,r) for k,r in refs.items())
    out["metadata/REFERENCES.md"] = "# Primary sources · 原始文献\n\n"+ "\n\n".join(reference(r) for r in refs.values())+"\n\nML22070A148 · ADAMS technical paper, released in 2022. Conference and proceedings publisher unverified / 会议及出版方待核实。\n"
    for zh in (False,True):
        make_pages(catalog,out,zh)
    return out


def build(check=False):
    pending = []
    for dest,text in generate().items():
        p = ROOT/dest
        if not p.exists() or p.read_bytes()!=text.encode("utf-8"):
            pending.append(dest)
            if not check:
                p.parent.mkdir(exist_ok=True,parents=True)
                p.write_text(text,encoding="utf8")
    if check and pending:
        raise ValueError("Generated files differ: "+", ".join(pending))
    print(f"{len(pending)} generated files changed")


if __name__=="__main__":
    build()
