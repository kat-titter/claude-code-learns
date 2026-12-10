#!/usr/bin/env python3
"""Render the weekly report as an email: a thesis line, one figure, then changes as bullets that cite their pull requests.

Usage: report-email.py REPORT.json OUT_DIR      writes OUT_DIR/report.html and OUT_DIR/report.txt
       report-email.py --test
REPORT.json (the weekly agent writes it; wording is the agent's, layout is this script's):
  {"title": "Weekly report", "period": "Dec 2 to Dec 9", "thesis": "one sentence: the week's main result",
   "projects": [{"name": "an essay", "merged": 4, "open": 1, "headline": "what the reader can now see or do",
                 "changes": [{"text": "a change, in plain words with its technical detail", "prs": [[12, URL], ...]}],
                 "waiting": [{"text": "what needs a yes", "prs": [[13, URL]]}], "next": "one line"}],
   "quiet": ["project", ...],
   "harness": [{"heading": "New practice from X", "items": [{"text": "...", "prs": [...], "refs": [1]}]}],
   "refs": [{"n": 1, "text": "Author, title, date", "url": URL}],
   "note": "what this run could not see"}
Design, read as a science figure and a methods section: one thesis line; Figure 1, the week's merged and open pull
requests per project as bars with square ends, labels on the right, rows ranked; each change one bullet with its
pull requests cited in brackets like references, [#12, #14], each number a link to the record; sources numbered at the
end. Plain HTML tables only, so it renders the same in every mail client and in dark mode, with no images to attach.
"""
import html, json, os, sys

INK, GREY, RULE, MERGED, OPEN = '#111111', '#6b6b6b', '#e2e2e2', '#1a7f37', '#c9c9c9'
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


# ---- the core: pure text in, text out ----------------------------------------------------------------------------

def esc(s):
    return html.escape(str(s), quote=True)


def cite_html(prs, refs=()):
    """[#12, #14] with each number linked, then [1] for numbered sources; empty when there is nothing to cite."""
    parts = [f'<a href="{esc(u)}" style="color:{INK}">#{n}</a>' for n, u in prs]
    parts += [f'<a href="#ref{r}" style="color:{INK}">{r}</a>' for r in refs]
    return f' <span style="color:{GREY};white-space:nowrap">[{", ".join(parts)}]</span>' if parts else ''


def cite_text(prs, refs=()):
    parts = [f'#{n}' for n, _ in prs] + [str(r) for r in refs]
    return f' [{", ".join(parts)}]' if parts else ''


def figure(projects, width=170):
    """Figure 1 as a table: one row per project, merged bar then open bar, ranked, counts on the right. Bars are
    fixed-width inline blocks, so a narrow phone screen cannot squeeze one row more than another."""
    rows = sorted(projects, key=lambda p: (-p.get('merged', 0), -p.get('open', 0), p['name']))
    top = max([p.get('merged', 0) + p.get('open', 0) for p in rows] + [1])
    block = 'display:inline-block;height:12px;vertical-align:middle;'
    out = []
    for p in rows:
        m, o = p.get('merged', 0), p.get('open', 0)
        wm, wo = round(width * m / top), round(width * o / top)
        bar = (f'<span style="{block}width:{wm}px;background:{MERGED}"></span>' if wm else '') + \
              (f'<span style="{block}width:{wo}px;background:{OPEN}"></span>' if wo else '')
        label = f'{m}' + (f' + {o}' if o else '')
        out.append(f'<tr><td style="text-align:right;padding:3px 8px 3px 0;white-space:nowrap;font-size:13px">{esc(p["name"])}</td>'
                   f'<td style="padding:3px 0;white-space:nowrap">{bar}'
                   f'<span style="font-size:12px;color:{GREY};padding-left:6px;vertical-align:middle">{label}</span></td></tr>')
    return ('<table cellspacing="0" cellpadding="0" style="border-collapse:collapse;margin:8px 0 4px">' + ''.join(out) + '</table>'
            f'<p style="margin:2px 0 18px;font-size:12px;color:{GREY}"><b style="color:{INK}">Figure 1.</b> Pull requests per '
            f'project this week, merged <span style="color:{MERGED}">■</span> + open and waiting '
            f'<span style="color:#999">■</span>. Ranked by merged; bar length to scale.</p>')


def bullets(items):
    lis = ''.join(f'<li style="margin:0 0 6px">{esc(i["text"])}{cite_html(i.get("prs", []), i.get("refs", []))}</li>' for i in items)
    return f'<ul style="margin:6px 0 10px;padding-left:20px">{lis}</ul>' if items else ''


def render_html(r):
    h = [f'<div style="font-family:{FONT};color:{INK};max-width:640px;line-height:1.5;font-size:15px">',
         f'<h2 style="margin:0;font-size:20px;font-weight:600">{esc(r.get("title", "Weekly report"))}, {esc(r["period"])}</h2>',
         f'<p style="margin:6px 0 4px;font-size:16px">{esc(r["thesis"])}</p>',
         figure(r['projects']),
         f'<h3 style="font-size:16px;border-bottom:1px solid {RULE};padding-bottom:4px;margin:22px 0 8px">1. Projects</h3>']
    for p in sorted(r['projects'], key=lambda p: -p.get('merged', 0)):
        h.append(f'<p style="margin:14px 0 2px"><b>{esc(p["name"])}</b> · {esc(p["headline"])}</p>')
        h.append(bullets(p.get('changes', [])))
        if p.get('waiting'):
            h.append(f'<p style="margin:0 0 2px;font-size:14px">Waiting on you:</p>' + bullets(p['waiting']))
        if p.get('next'):
            h.append(f'<p style="margin:0 0 4px;font-size:14px;color:{GREY}">Next: {esc(p["next"])}</p>')
    if r.get('quiet'):
        h.append(f'<p style="font-size:14px;color:{GREY}">Quiet this week: {esc(", ".join(r["quiet"]))}.</p>')
    h.append(f'<h3 style="font-size:16px;border-bottom:1px solid {RULE};padding-bottom:4px;margin:26px 0 8px">2. Harness</h3>')
    for sec in r.get('harness', []):
        h.append(f'<p style="margin:12px 0 2px"><b>{esc(sec["heading"])}</b></p>' + bullets(sec.get('items', [])))
    if r.get('refs'):
        h.append(f'<p style="margin:22px 0 4px;font-size:13px"><b>Sources</b></p><ol style="margin:0;padding-left:20px;font-size:13px;color:{GREY}">'
                 + ''.join(f'<li id="ref{x["n"]}" value="{x["n"]}"><a href="{esc(x["url"])}" style="color:{GREY}">{esc(x["text"])}</a></li>'
                           for x in r['refs']) + '</ol>')
    if r.get('note'):
        h.append(f'<p style="margin:14px 0 0;font-size:12px;color:{GREY}">{esc(r["note"])}</p>')
    return '\n'.join(h + ['</div>'])


def render_text(r):
    t = [f'{r.get("title", "Weekly report")}, {r["period"]}', r['thesis'], '', 'FIGURE 1. Pull requests per project (merged, open)']
    for p in sorted(r['projects'], key=lambda p: (-p.get('merged', 0), p['name'])):
        t.append(f'  {p["name"]}: {p.get("merged", 0)} merged, {p.get("open", 0)} open')
    t += ['', '1. PROJECTS']
    for p in sorted(r['projects'], key=lambda p: -p.get('merged', 0)):
        t += ['', f'{p["name"]}: {p["headline"]}']
        t += [f'  - {i["text"]}{cite_text(i.get("prs", []), i.get("refs", []))}' for i in p.get('changes', [])]
        t += [f'  Waiting on you: {i["text"]}{cite_text(i.get("prs", []))}' for i in p.get('waiting', [])]
        if p.get('next'):
            t.append(f'  Next: {p["next"]}')
    if r.get('quiet'):
        t += ['', 'Quiet this week: ' + ', '.join(r['quiet']) + '.']
    t += ['', '2. HARNESS']
    for sec in r.get('harness', []):
        t += ['', sec['heading']] + [f'  - {i["text"]}{cite_text(i.get("prs", []), i.get("refs", []))}' for i in sec.get('items', [])]
    if r.get('refs'):
        t += ['', 'SOURCES'] + [f'  {x["n"]}. {x["text"]} {x["url"]}' for x in r['refs']]
    if r.get('note'):
        t += ['', r['note']]
    return '\n'.join(t) + '\n'


def self_test():
    r = {'period': 'Dec 2 to Dec 9', 'thesis': 'Two projects shipped.',
         'projects': [{'name': 'a', 'merged': 3, 'open': 1, 'headline': 'h',
                       'changes': [{'text': 'x', 'prs': [[1, 'https://e/1'], [2, 'https://e/2']]}], 'next': 'n'},
                      {'name': 'b', 'merged': 5, 'headline': 'h2', 'changes': []}],
         'harness': [{'heading': 'X', 'items': [{'text': 'y', 'refs': [1]}]}],
         'refs': [{'n': 1, 'text': 'A post', 'url': 'https://e/p'}]}
    h, t = render_html(r), render_text(r)
    assert '[<a href="https://e/1" style="color:#111111">#1</a>, <a href="https://e/2"' in h, 'PR citations link out'
    assert h.index('>b<') < h.index('>a<'), 'figure ranks by merged'
    assert '  - x [#1, #2]' in t and '  1. A post https://e/p' in t and '<' not in t, 'plain text keeps the citations'
    assert 'width:170px' in h, 'the largest total spans the full bar width'
    print('self-test ok: citations link, figure ranks, plain text matches')


# ---- the shell ----------------------------------------------------------------------------------------------------

def main():
    if sys.argv[1:] == ['--test']:
        return self_test()
    if len(sys.argv) != 3 or sys.argv[1] in ('-h', '--help'):
        print(__doc__.strip()); return
    r = json.load(open(sys.argv[1]))
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, body in (('report.html', render_html(r)), ('report.txt', render_text(r))):
        with open(os.path.join(sys.argv[2], name), 'w', encoding='utf-8') as f:
            f.write(body)
    print(os.path.join(sys.argv[2], 'report.html'))


if __name__ == '__main__':
    main()
