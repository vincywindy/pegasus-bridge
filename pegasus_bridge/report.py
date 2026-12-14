"""Escaped, self-contained reports. The source trees are never used as report destinations."""

import json
from collections import Counter
from html import escape

STATES = {
    "ready": "待复制",
    "check": "待比对",
    "skip": "已跳过",
    "same": "内容相同",
    "done": "已复制",
    "error": "失败",
}


def amount(size):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:,.2f} {unit}"
        size /= 1024


def summary(args, rows, issues, free):
    return {
        "mode": args.mode,
        "counts": dict(Counter(r.status for r in rows)),
        "estimated_new_bytes": sum(r.need for r in rows),
        "initial_free_bytes": free,
        "issues": issues,
        "items": [
            {
                "platform": r.platform,
                "title": r.game.title,
                "status": r.status,
                "config": r.game.config.relative_to(args.source).as_posix(),
                "line": r.game.line,
                "files": r.game.files,
                "notes": r.notes,
                "estimated_bytes": r.size,
                "target": f"{r.kind}/{r.platform}/{r.name}" if r.name else "",
                "parts": [{"path": r.path(part).as_posix(), "sha256": part.digest} for part in r.parts]
                if r.name
                else [],
                "cover": r.art.name.as_posix() if r.art else "",
            }
            for r in rows
        ],
    }


def render(data):
    counts, entries = data["counts"], data["items"]
    title = "迁移预览" if data["mode"] == "plan" else "执行结果"
    stats = "　".join(f"{name} <b>{counts[k]:,}</b>" for k, name in STATES.items() if k in counts)
    platforms = "".join(
        f"<option>{escape(s)}</option>"
        for s in sorted({r["platform"] for r in entries if r["platform"]})
    )
    problems = "".join(f"<li>{escape(s)}</li>" for s in data["issues"])
    rows = []
    for r in entries:
        status, platform = r["status"], escape(r["platform"])
        warning = bool(r["notes"] or status in {"error", "skip"})
        note = "<br>".join(escape(s) for s in r["notes"])
        src = f"{escape(r['config'])} · L{r['line']}"
        files = "<br>".join(escape(s) for s in r["files"])
        hashes = "<br>".join(escape(p["path"] + "  " + p["sha256"]) for p in r["parts"] if p["sha256"])
        rows.append(f"""<tr data-p="{platform}" data-w="{int(warning)}">
        <td><span class="{status}">{STATES[status]}</span></td><td>{platform}</td>
        <td><details><summary>{escape(r["title"]) or "（缺标题）"}</summary>{src}<br>{files}<br>{hashes}</details>
        <small>{escape(r["target"])}</small></td>
        <td>{amount(r["estimated_bytes"])}</td><td>{note}</td></tr>""")
    return (
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
    <title>Pegasus Bridge · """
        + title
        + """</title><style>
    *{box-sizing:border-box} body{font:15px/1.65 system-ui,sans-serif;background:#f3f6f5;margin:0;color:#173735}
    main{max-width:1400px;margin:auto;padding:32px 4%} header{padding:28px;background:#123b3b;color:white;border-radius:16px}
    h1{margin:6px 0 14px;line-height:1.35} strong,header b{color:#96f2cf} b{font-variant-numeric:tabular-nums}
    label{margin-left:16px} nav{margin:26px 0 14px} select,input{font:inherit;padding:8px;border:1px solid #c6d9d1;border-radius:6px}
    section{overflow:auto;background:white;border-radius:12px} table{width:100%;text-align:left;border-collapse:collapse;min-width:820px}
    td,th{padding:13px 14px;border-bottom:1px solid #e6efea;vertical-align:top}td:nth-child(3){width:36%}
    td:nth-child(4),td:first-child{white-space:nowrap}th{background:#daebe5}summary{font-weight:600;cursor:pointer}
    details,small{overflow-wrap:anywhere}small{color:#526c68}td:last-child{width:32%;overflow-wrap:anywhere}
    td span{color:#006b54;font-weight:600}.skip,.error,li{color:#a23f20}footer{margin:16px 0;color:#42665e}
    </style><main><header><strong>PEGASUS BRIDGE　/　ROMM</strong>"""
        + f"""
    <h1>{title} · {len(entries):,} 条</h1><div>{stats}</div>
    预计新增 <b>{amount(data["estimated_new_bytes"])}</b>　执行前可用 <b>{amount(data["initial_free_bytes"])}</b>
    </header><ul>{problems}</ul>
    <nav><input type="search" placeholder="查找游戏、文件或警告" id="q">
    <select id="p"><option value="">全部平台</option>{platforms}</select>
    <label><input type="checkbox" id="w"> 仅看备注和异常</label>　<output id="n"></output></nav>
    <section><table><thead><tr><th>状态</th><th>平台</th><th>游戏与目标路径</th><th>估算</th><th>备注 / 原因</th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></section>"""
        + """
    <footer>点击游戏名查看来源行号、文件和已计算的 SHA-256。预览不校验完整内容。估算不含 XML、文件系统开销和可能的重复封面差额。报告含本地文件名，请勿公开上传。</footer>
    </main><script>
    const el=id=>document.getElementById(id), rows=[...document.querySelectorAll('tbody tr')];
    function filter(){let count=0;const term=el('q').value.toLowerCase();
      for(const r of rows){r.hidden=(el('w').checked&&r.dataset.w==='0')||
        (el('p').value&&el('p').value!==r.dataset.p)||!r.textContent.toLowerCase().includes(term);
        if(!r.hidden)count++}el('n').textContent=count+' 条'}
    document.addEventListener('input',filter);filter()
    </script></html>"""
    )


def save(report, data):
    output = (
        json.dumps(data, ensure_ascii=False, indent=2)
        if report.name.lower().endswith(".json")
        else render(data)
    )
    report.write(output)
