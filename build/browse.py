"""Browse pages: every record, grouped by collection and date. Called from build.py.

  browse.html                    overview: one card per collection, links by year/section
  browse/boarddocs-YYYY.html     meetings of that year, each with its numbered agenda items + attachments
  browse/boarddocs-policies.html board policies
  browse/video.html              meeting transcripts by year
  browse/website.html            current district website, by site
  browse/wayback-YYYY.html       archived pages, by snapshot year then site
  browse/pac.html                PTSA PAC minutes, by school and school year
  browse/ief.html                Education Foundation records
"""
import html, re
from collections import defaultdict

e = html.escape

COLL_ORDER = ["boarddocs", "video", "website", "wayback", "pac", "ief"]
COLL_BLURB = {
    "boarddocs": "Board of Education meetings since December 2011: agendas, each agenda item, minutes and attachments.",
    "video": "Machine transcripts of recorded board meetings, with slides.",
    "website": "Pages and documents from the current district website (irvingtonschools.org and the school sites).",
    "wayback": "Pages and documents from earlier district websites, as preserved by the Internet Archive, by snapshot year.",
    "pac": "Parent Advisory Committee minutes posted by the Irvington PTSA.",
    "ief": "Irvington Education Foundation grant lists and program pages.",
}
HOST_LABEL = {
    "irvingtonschools.org": "District website", "www.irvingtonschools.org": "District website",
    "ihs.irvingtonschools.org": "Irvington High School", "ims.irvingtonschools.org": "Irvington Middle School",
    "mss.irvingtonschools.org": "Main Street School", "dl.irvingtonschools.org": "Dows Lane Elementary",
    "athletics.irvingtonschools.org": "Athletics", "resources.finalsite.net": "Documents posted on the district website",
}
HOST_ORDER = ["www.irvingtonschools.org", "irvingtonschools.org", "dl.irvingtonschools.org", "mss.irvingtonschools.org",
              "ims.irvingtonschools.org", "ihs.irvingtonschools.org", "athletics.irvingtonschools.org",
              "resources.finalsite.net"]
PAC_SCHOOLS = [("Dows Lane", r"\b(DL|Dows Lane)\b"), ("Main Street School", r"\b(MSS|Main Street)\b"),
               ("Irvington Middle School", r"\bIMS\b"), ("Irvington High School", r"\bIHS\b")]


def host_label(h):
    return HOST_LABEL.get(h, "Other sites linked from the district website")


def host_rank(h):
    return HOST_ORDER.index(h) if h in HOST_ORDER else len(HOST_ORDER)


def item_key(title):
    """'Regular Meeting | 10.12 Foo' -> (10, 12) for natural sort."""
    part = title.split(" | ")[1] if " | " in title else title
    m = re.match(r"\s*(\d+(?:\.\d+)*)", part)
    return tuple(int(x) for x in m.group(1).split(".")) if m else (9999,)


def row(r, extra=""):
    d = r["date"] or "undated"
    return (f'<li><span class="d">{e(d)}</span><span class="t"><a href="../{r["href"]}">{e(r["dtitle"])}</a>'
            f'{extra}</span></li>')


def filter_box(n):
    return (f'<p class="bfilter"><input type="search" id="bf" placeholder="Filter these {n:,} records by title" '
            f'aria-label="Filter by title"> <span id="bfn"></span></p>')


def meeting_folder(r):
    p = r["id"].split("/")
    return p[2] if len(p) > 2 and p[1] == "meetings" else None


def crumb_target(r):
    """Where the 'Browse' breadcrumb on a record's own page points (path relative to site root, label)."""
    c, y = r["coll"], (r["date"] or "")[:4]
    if c == "boarddocs":
        if r["kind"] == "policy" or not y:
            return "browse/boarddocs-policies.html", "BoardDocs › Policies"
        return f"browse/boarddocs-{y}.html#m{meeting_folder(r)}", f"BoardDocs › {y}"
    if c == "wayback":
        return f"browse/wayback-{y or 'undated'}.html", f"Internet Archive › {y or 'undated'}"
    names = {"video": "Meeting transcripts", "website": "District website", "pac": "PTSA PAC minutes",
             "ief": "Education Foundation"}
    return f"browse/{c}.html", names[c]


def build(rows, page, write, source_label):
    by = defaultdict(list)
    for r in rows:
        by[r["coll"]].append(r)
    video_by_date = defaultdict(list)
    for r in by["video"]:
        video_by_date[r["date"]].append(r)
    sections = {}  # coll -> list of (label, href, count)

    # --- BoardDocs: one page per year, grouped by meeting ---
    meetings = defaultdict(lambda: {"meeting": None, "minutes": [], "items": [], "files": [], "date": "", "name": ""})
    policies = []
    for r in by["boarddocs"]:
        mf = meeting_folder(r)
        if r["kind"] == "policy" or not mf:
            policies.append(r)
            continue
        m = meetings[mf]
        m["date"] = r["date"] or m["date"]
        m["name"] = m["name"] or r["title"].split(" | ")[0].strip()
        k = r["kind"]
        if k == "meeting":
            m["meeting"] = r
        elif k == "minutes":
            m["minutes"].append(r)
        elif k == "agenda item":
            m["items"].append(r)
        else:
            m["files"].append(r)
    years = defaultdict(list)
    for mf, m in meetings.items():
        years[m["date"][:4]].append((m["date"], mf))
    bd_years = sorted(years, reverse=True)
    sections["boarddocs"] = []
    for y in bd_years:
        n = sum(len(meetings[mf]["items"]) + len(meetings[mf]["files"]) + len(meetings[mf]["minutes"]) + 1
                for _, mf in years[y])
        sections["boarddocs"].append((y, f"browse/boarddocs-{y}.html", n))
        ynav = " ".join(f'<a href="boarddocs-{x}.html"{" aria-current=page" if x == y else ""}>{x}</a>' for x in bd_years)
        out = [f'<p class="crumbs"><a href="../browse.html">Browse</a> › BoardDocs</p>',
               f'<h1>Board of Education records, {y}</h1>',
               f'<p class="years">{ynav} <a href="boarddocs-policies.html">Policies</a></p>',
               f'<p class="note">{len(years[y])} meetings. Each lists its agenda items in order, '
               f'with attachments under the item they belong to.</p>', filter_box(n)]
        for d, mf in sorted(years[y], reverse=True):
            m = meetings[mf]
            items = sorted(m["items"], key=lambda r: item_key(r["title"]))
            by_item = defaultdict(list)
            loose = []
            ititles = {" | ".join(r["title"].split(" | ")[:2]): r for r in items}
            for f in sorted(m["files"], key=lambda r: r["title"]):
                key = " | ".join(f["title"].split(" | ")[:2])
                (by_item[key] if key in ititles else loose).append(f)
            links = []
            if m["meeting"]:
                links.append(f'<a href="../{m["meeting"]["href"]}">Agenda</a>')
            links += [f'<a href="../{r["href"]}">Minutes</a>' for r in m["minutes"]]
            links += [f'<a href="../{v["href"]}">▶ Video transcript</a>' for v in video_by_date.get(d, [])]
            src = (m["meeting"] or (items or m["minutes"] or m["files"])[0])["url"]
            links.append(f'<a href="{e(src)}" rel="noopener">BoardDocs</a>')
            out.append(f'<section class="grp mtg" id="m{e(mf)}"><h2><span class="d">{e(d)}</span> {e(m["name"])}</h2>'
                       f'<p class="links">{" · ".join(links)}</p><ul class="blist items">')
            for it in items:
                label = it["title"].split(" | ", 1)[-1]
                sub = ""
                files = by_item.get(" | ".join(it["title"].split(" | ")[:2]), [])
                if files:
                    sub = '<ul class="att">' + "".join(
                        f'<li><a href="../{f["href"]}">{e(f["dtitle"].split(" | ")[-1])}</a></li>' for f in files) + "</ul>"
                out.append(f'<li><a href="../{it["href"]}">{e(label)}</a>{sub}</li>')
            for f in loose:
                out.append(f'<li><a href="../{f["href"]}">{e(f["dtitle"].split(" | ")[-1])}</a> <span class="k">attachment</span></li>')
            out.append("</ul></section>")
        write(f"browse/boarddocs-{y}.html", page(f"BoardDocs {y}", "".join(out), 1, BROWSE_JS))
    pol = sorted(policies, key=lambda r: r["dtitle"])
    sections["boarddocs"].append(("Policies", "browse/boarddocs-policies.html", len(pol)))
    write("browse/boarddocs-policies.html", page("Board policies", (
        '<p class="crumbs"><a href="../browse.html">Browse</a> › BoardDocs</p><h1>Board policies</h1>'
        f'<p class="years"><a href="boarddocs-{bd_years[0]}.html">Meetings by year</a></p>'
        '<p class="note">Policy pages captured from BoardDocs. This is a partial set; the full, current policy manual '
        'is on <a href="https://go.boarddocs.com/ny/iufsd/Board.nsf/Public" rel="noopener">BoardDocs</a>.</p>'
        '<ul class="blist">' + "".join(f'<li><span class="t"><a href="../{r["href"]}">{e(r["dtitle"])}</a></span></li>' for r in pol)
        + "</ul>"), 1))

    # --- Video ---
    vy = defaultdict(list)
    for r in by["video"]:
        vy[r["date"][:4]].append(r)
    out = ['<p class="crumbs"><a href="../browse.html">Browse</a></p><h1>Board meeting transcripts</h1>',
           '<p class="years">' + " ".join(f'<a href="#y{y}">{y}</a>' for y in sorted(vy, reverse=True)) + "</p>",
           filter_box(len(by["video"]))]
    for y in sorted(vy, reverse=True):
        out.append(f'<section class="grp" id="y{y}"><h2>{y} <span class="n">{len(vy[y])}</span></h2><ul class="blist">')
        out += [row(r) for r in sorted(vy[y], key=lambda r: r["date"], reverse=True)]
        out.append("</ul></section>")
    write("browse/video.html", page("Meeting transcripts", "".join(out), 1, BROWSE_JS))
    sections["video"] = [(y, f"browse/video.html#y{y}", len(vy[y])) for y in sorted(vy, reverse=True)]

    # --- Website: by site ---
    wh = defaultdict(list)
    for r in by["website"]:
        h = r["id"].split("/")[2]
        wh[host_label(h)].append((host_rank(h), r))
    groups = sorted(wh.items(), key=lambda kv: min(k for k, _ in kv[1]))
    out = ['<p class="crumbs"><a href="../browse.html">Browse</a></p><h1>District website</h1>',
           '<p class="note">Pages and documents captured from the current district and school websites. '
           'Dates are when the page or file was posted or last changed, where known.</p>',
           '<p class="years">' + " ".join(f'<a href="#s{i}">{e(lbl)}</a>' for i, (lbl, _) in enumerate(groups)) + "</p>",
           filter_box(len(by["website"]))]
    sections["website"] = []
    for i, (lbl, rs) in enumerate(groups):
        rs = sorted((r for _, r in rs), key=lambda r: (r["date"] or "0000", r["dtitle"].lower()), reverse=True)
        sections["website"].append((lbl, f"browse/website.html#s{i}", len(rs)))
        out.append(f'<section class="grp" id="s{i}"><h2>{e(lbl)} <span class="n">{len(rs)}</span></h2><ul class="blist">')
        out += [row(r) for r in rs]
        out.append("</ul></section>")
    write("browse/website.html", page("District website", "".join(out), 1, BROWSE_JS))

    # --- Wayback: by snapshot year, then site ---
    wy = defaultdict(list)
    for r in by["wayback"]:
        wy[r["date"][:4] or "undated"].append(r)
    wyears = sorted(wy, reverse=True)
    sections["wayback"] = [(y, f"browse/wayback-{y}.html", len(wy[y])) for y in wyears]
    for y in wyears:
        hosts = defaultdict(list)
        for r in wy[y]:
            hosts[r["id"].split("/")[1]].append(r)
        ynav = " ".join(f'<a href="wayback-{x}.html"{" aria-current=page" if x == y else ""}>{x}</a>' for x in wyears)
        out = ['<p class="crumbs"><a href="../browse.html">Browse</a> › Internet Archive</p>',
               f'<h1>Archived district web pages, {y}</h1><p class="years">{ynav}</p>',
               '<p class="note">Grouped by the year of the Internet Archive snapshot. Every record links to the dated snapshot.</p>',
               filter_box(len(wy[y]))]
        for h in sorted(hosts, key=lambda h: (host_rank(h), h)):
            rs = sorted(hosts[h], key=lambda r: (r["date"], r["dtitle"].lower()), reverse=True)
            out.append(f'<section class="grp"><h2>{e(HOST_LABEL.get(h, h))} <span class="n">{len(rs)}</span></h2><ul class="blist">')
            out += [row(r) for r in rs]
            out.append("</ul></section>")
        write(f"browse/wayback-{y}.html", page(f"Internet Archive {y}", "".join(out), 1, BROWSE_JS))

    # --- PAC: by school, then school year ---
    pg = defaultdict(lambda: defaultdict(list))
    for r in by["pac"]:
        folder = r["id"].split("/")[1]
        school = next((s for s, rx in PAC_SCHOOLS if re.search(rx, folder + " " + r["title"])), "Other")
        sy = re.match(r"(\d{4}-\d\d)", folder)
        pg[school][sy.group(1) if sy else "Other"].append(r)
    order = [s for s, _ in PAC_SCHOOLS] + ["Other"]
    out = ['<p class="crumbs"><a href="../browse.html">Browse</a></p><h1>PTSA PAC minutes</h1>',
           '<p class="years">' + " ".join(f'<a href="#p{i}">{e(s)}</a>' for i, s in enumerate(order) if s in pg) + "</p>",
           filter_box(len(by["pac"]))]
    sections["pac"] = []
    for i, s in enumerate(order):
        if s not in pg:
            continue
        n = sum(len(v) for v in pg[s].values())
        sections["pac"].append((s, f"browse/pac.html#p{i}", n))
        out.append(f'<section class="grp" id="p{i}"><h2>{e(s)} <span class="n">{n}</span></h2>')
        for sy in sorted(pg[s], reverse=True):
            out.append(f'<h3>{e(sy)}</h3><ul class="blist">')
            out += [row(r) for r in sorted(pg[s][sy], key=lambda r: r["date"] or "9999", reverse=True)]
            out.append("</ul>")
        out.append("</section>")
    write("browse/pac.html", page("PTSA PAC minutes", "".join(out), 1, BROWSE_JS))

    # --- IEF ---
    rs = sorted(by["ief"], key=lambda r: (r["date"], r["dtitle"]), reverse=True)
    write("browse/ief.html", page("Education Foundation", (
        '<p class="crumbs"><a href="../browse.html">Browse</a></p><h1>Irvington Education Foundation</h1>'
        '<p class="note">Grant lists and program pages, mostly from the Foundation\'s former website as preserved by '
        'the Internet Archive (dates are snapshot dates).</p>' + filter_box(len(rs))
        + '<section class="grp"><ul class="blist">' + "".join(row(r) for r in rs) + "</ul></section>"), 1, BROWSE_JS))
    sections["ief"] = [("All records", "browse/ief.html", len(rs))]

    # --- Overview ---
    out = ['<h1>Browse the archive</h1><p>Every record in the archive, arranged by where it came from and when. '
           'To find something specific, <a href="index.html">search</a> instead.</p><div class="cards">']
    for c in COLL_ORDER:
        if not by[c]:
            continue
        dates = sorted(r["date"] for r in by[c] if r["date"])
        span = f"{dates[0][:4]}–{dates[-1][:4]}" if dates else ""
        links = " ".join(f'<a href="{h}">{e(lbl)}<span class="n">{n:,}</span></a>' for lbl, h, n in sections[c])
        out.append(f'<section class="card"><h2>{e(source_label[c])}</h2>'
                   f'<p class="note">{len(by[c]):,} records · {span}</p><p>{e(COLL_BLURB[c])}</p>'
                   f'<p class="chips">{links}</p></section>')
    out.append("</div>")
    write("browse.html", page("Browse", "".join(out), 0))


BROWSE_JS = '<script src="../static/browse.js" defer></script>'
