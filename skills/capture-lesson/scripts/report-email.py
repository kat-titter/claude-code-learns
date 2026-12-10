#!/usr/bin/env python3
"""Render the weekly report as an email built from blocks the agent picks for the week, laid out like a short paper.

Usage: report-email.py REPORT.json OUT_DIR      writes OUT_DIR/report.html and OUT_DIR/report.txt
       report-email.py --test
REPORT.json: {"title", "period", "thesis", "blocks": [...], "refs": [{"n", "text", "url"}], "note"}
Blocks, in any order and number; choose what this week's work needs, not the same set every week:
  {"type": "stats", "items": [{"value": "105", "label": "pull requests merged"}, ...]}      at most three numbers
  {"type": "action", "title": "Needs you", "items": [ITEM, ...]}                             the pink callout
  {"type": "bars", "title": "the figure's claim", "caption": "one line", "rows": [{"name", "merged", "open"}]}
  {"type": "section", "title": "Projects"}                                                   a numbered heading
  {"type": "project", "name", "status": "shipped"|"in progress"|"needs you"|"paused", "headline",
   "changes": [ITEM, ...], "next": "one line"}
  {"type": "list", "title", "items": [ITEM, ...]}
  {"type": "table", "caption", "columns": [...], "rows": [[...], ...]}                       a comparison
  {"type": "quote", "text", "source": REF number}                                           one line worth reading
ITEM = {"text": "plain words with the technical detail", "prs": [[12, URL], ...], "refs": [1]}
Design, read as a short paper: a thesis line; numbers and a figure before prose; what needs the person first, in pink;
each change one bullet citing its pull requests in brackets [#12, #14], each a link to the record; sources numbered.
Figures follow the science-figure rules: numbered, a title that states the claim and a one-line description below,
the legend below the plot, an axis with its scale and title, bars to scale with square ends and no outline, value
labels on the right, row labels right-aligned to the axis, rows ranked. Two accents only: green for merged, ready and
GitHub; pink for what needs the person, or one highlight. Plain HTML tables, inline styles and fixed-width bars, so it
renders the same in every mail client and on a phone, with no images to attach.
"""
import html, json, os, sys

INK, GREY, RULE = '#141414', '#666666', '#e4e4e0'
GREEN, PINK, PINK_BG, PINK_SOFT = '#1a7f37', '#c2185b', '#fdf0f4', '#eaa9c0'
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Helvetica,Arial,sans-serif"
STATUS = {'shipped': GREEN, 'in progress': GREY, 'needs you': PINK, 'paused': GREY}
BAR_W = 170                                     # px for the largest total; fits a 390 px phone beside the row labels


# ---- the core: pure, data in, text out ---------------------------------------------------------------------------

def esc(s):
    return html.escape(str(s), quote=True)


def nobreak(s):
    """A hyphen between letters never breaks a line ("public-ready", "claude-code-learns")."""
    return esc(s).replace('-', '\u2011')


def cite_html(item):
    parts = [f'<a href="{esc(u)}" style="color:{GREEN};text-decoration:none">#{n}</a>' for n, u in item.get('prs', [])]
    parts += [f'<a href="#ref{r}" style="color:{GREY};text-decoration:none">{r}</a>' for r in item.get('refs', [])]
    return f'&nbsp;<span style="color:{GREY};white-space:nowrap;font-size:13px">[{", ".join(parts)}]</span>' if parts else ''


def cite_text(item):
    parts = [f'#{n}' for n, _ in item.get('prs', [])] + [str(r) for r in item.get('refs', [])]
    return f' [{", ".join(parts)}]' if parts else ''


def ul(items, size=15):
    lis = ''.join(f'<li style="margin:0 0 7px;padding-left:2px">{esc(i["text"])}{cite_html(i)}</li>' for i in items)
    return f'<ul style="margin:6px 0 4px;padding-left:18px;font-size:{size}px">{lis}</ul>' if items else ''


def nice_max(v):
    """The axis end: the smallest of 1, 2, 2.5, 3, 4, 5 x a power of ten that holds v, so bars use most of the width."""
    step = 1
    while True:
        for m in (1, 2, 2.5, 3, 4, 5):
            if m * step >= v:
                return int(m * step) if m * step == int(m * step) else m * step
        step *= 10


class Html:
    def __init__(self):
        self.figs = 0

    def stats(self, b):
        cells = ''.join(f'<td style="padding:10px 14px 10px 0;vertical-align:top;width:{100 // len(b["items"][:3])}%">'
                        f'<div style="font-size:26px;font-weight:600;line-height:1.1">{esc(i["value"])}</div>'
                        f'<div style="font-size:12px;color:{GREY};margin-top:3px">{esc(i["label"])}</div></td>' for i in b['items'][:3])
        return (f'<table cellspacing="0" cellpadding="0" style="width:100%;border-collapse:collapse;margin:14px 0 6px;'
                f'border-top:1px solid {RULE};border-bottom:1px solid {RULE}"><tr>{cells}</tr></table>')

    def action(self, b):
        return (f'<div style="background:{PINK_BG};border-left:3px solid {PINK};border-radius:0;padding:10px 14px;margin:18px 0">'
                f'<div style="font-size:13px;font-weight:600;color:{PINK}">{esc(b.get("title", "Needs you"))}</div>'
                f'{ul(b["items"], 14)}</div>')

    def bars(self, b):
        self.figs += 1
        rows = sorted(b['rows'], key=lambda r: (-r.get('merged', 0), -r.get('open', 0), r['name']))
        axis = nice_max(max([r.get('merged', 0) + r.get('open', 0) for r in rows] + [1]))
        px = lambda v: round(BAR_W * v / axis)
        blk = 'display:inline-block;height:11px;vertical-align:middle;border-radius:0;'
        out = []
        for r in rows:
            m, o = r.get('merged', 0), r.get('open', 0)
            bar = (f'<span style="{blk}width:{px(m)}px;background:{GREEN}"></span>' if m else '') + \
                  (f'<span style="{blk}width:{px(o)}px;background:{PINK_SOFT}"></span>' if o else '')
            val = f'<span style="color:{GREEN}">{m}</span>' + (f'<span style="color:{PINK}"> + {o}</span>' if o else '')
            out.append(f'<tr><td style="text-align:right;padding:3px 8px 3px 0;white-space:nowrap;font-size:13px">{esc(r["name"])}</td>'
                       f'<td style="padding:3px 0;white-space:nowrap;border-left:1px solid {GREY}">{bar}'
                       f'<span style="font-size:12px;padding-left:6px;vertical-align:middle">{val}</span></td></tr>')
        # the x axis: its line and scale under the bars, then its title
        out.append(f'<tr><td></td><td style="padding:0"><table cellspacing="0" cellpadding="0" style="border-collapse:collapse;'
                   f'width:{BAR_W}px;border-top:1px solid {GREY}"><tr><td style="font-size:11px;color:{GREY};padding-top:2px">0</td>'
                   f'<td style="font-size:11px;color:{GREY};padding-top:2px;text-align:right">{axis}</td></tr>'
                   f'<tr><td colspan="2" style="font-size:11px;color:{GREY};text-align:center">pull requests</td></tr></table></td></tr>')
        legend = (f'<p style="margin:8px 0 0;font-size:12px;color:{GREY}">'
                  f'<span style="display:inline-block;width:10px;height:10px;background:{GREEN};vertical-align:-1px"></span> merged this week'
                  f'&nbsp;&nbsp;&nbsp;<span style="display:inline-block;width:10px;height:10px;background:{PINK_SOFT};vertical-align:-1px"></span> open, waiting</p>')
        title = b.get('title', 'Pull requests per project this week')
        cap = f' {esc(b["caption"])}' if b.get('caption') else ''
        return (f'<div style="margin:18px 0 20px">'
                f'<table cellspacing="0" cellpadding="0" style="border-collapse:collapse">{"".join(out)}</table>{legend}'
                f'<p style="margin:6px 0 0;font-size:13px"><b>Figure {self.figs}.</b> {esc(title)}.'
                f'<span style="color:{GREY}">{cap} Ranked by merged; bars to scale.</span></p></div>')

    def section(self, b):
        self.section_n = getattr(self, 'section_n', 0) + 1
        return (f'<h3 style="font-size:13px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:{GREY};'
                f'border-bottom:1px solid {RULE};padding-bottom:5px;margin:30px 0 4px">{self.section_n}. {esc(b["title"])}</h3>')

    def project(self, b):
        st, col = b.get('status', ''), STATUS.get(b.get('status', ''), GREY)
        chip = (f'&nbsp;<span style="font-size:11px;color:{col};border:1px solid {col};border-radius:3px;padding:0 5px;'
                f'white-space:nowrap;vertical-align:2px">{esc(st)}</span>') if st else ''
        nxt = (f'<p style="margin:2px 0 0;font-size:13px;color:{GREY}"><span style="color:{INK}">Next:</span> {esc(b["next"])}</p>'
               if b.get('next') else '')
        return (f'<div style="margin:16px 0 4px"><div style="font-size:16px;font-weight:600">{esc(b["name"])}{chip}</div>'
                f'<div style="font-size:14px;color:{GREY};margin:1px 0 0">{esc(b["headline"])}</div>{ul(b.get("changes", []))}{nxt}</div>')

    def list(self, b):
        head = f'<p style="margin:16px 0 0;font-size:15px;font-weight:600">{esc(b["title"])}</p>' if b.get('title') else ''
        return head + ul(b['items'])

    def table(self, b):
        th = ''.join(f'<th style="text-align:left;font-size:12px;color:{GREY};font-weight:600;padding:6px 10px 6px 0;'
                     f'border-bottom:1px solid {RULE}">{esc(c)}</th>' for c in b['columns'])
        trs = ''.join('<tr>' + ''.join(f'<td style="font-size:14px;padding:6px 10px 6px 0;border-bottom:1px solid {RULE};'
                                       f'vertical-align:top">{esc(c)}</td>' for c in row) + '</tr>' for row in b['rows'])
        cap = (f'<p style="margin:6px 0 18px;font-size:13px"><b>Table.</b> <span style="color:{GREY}">{esc(b["caption"])}</span></p>'
               if b.get('caption') else '')
        return f'<table cellspacing="0" cellpadding="0" style="border-collapse:collapse;width:100%;margin:12px 0 2px"><tr>{th}</tr>{trs}</table>{cap}'

    def quote(self, b):
        src = f' <a href="#ref{b["source"]}" style="color:{GREY};text-decoration:none">[{b["source"]}]</a>' if b.get('source') else ''
        return f'<p style="margin:14px 0;padding:2px 0 2px 12px;border-left:2px solid {GREEN};border-radius:0;font-size:15px">{esc(b["text"])}{src}</p>'


def render_html(r):
    h = Html()
    out = [f'<div style="font-family:{FONT};color:{INK};max-width:600px;line-height:1.55;font-size:15px">',
           f'<div style="font-size:12px;color:{GREY};letter-spacing:.04em">{esc(r.get("title", "Weekly report")).upper()} · {esc(r["period"])}</div>',
           f'<h2 style="margin:6px 0 0;font-size:21px;line-height:1.3;font-weight:600">{nobreak(r["thesis"])}</h2>']
    out += [getattr(h, b['type'])(b) for b in r['blocks']]
    if r.get('refs'):
        out.append(f'<div style="margin:30px 0 0;border-top:1px solid {RULE};padding-top:8px;font-size:12px;color:{GREY}">'
                   f'<b style="color:{INK}">Sources</b><ol style="margin:4px 0 0;padding-left:18px">' +
                   ''.join(f'<li id="ref{x["n"]}" value="{x["n"]}" style="margin:0 0 3px"><a href="{esc(x["url"])}" '
                           f'style="color:{GREY}">{esc(x["text"])}</a></li>' for x in r['refs']) + '</ol></div>')
    if r.get('note'):
        out.append(f'<p style="margin:12px 0 0;font-size:12px;color:{GREY}">{esc(r["note"])}</p>')
    return '\n'.join(out + ['</div>'])


def render_text(r):
    t, sec, fig = [f'{r.get("title", "Weekly report")}, {r["period"]}', r['thesis'], ''], 0, 0
    for b in r['blocks']:
        k = b['type']
        if k == 'stats':
            t.append('   '.join(f'{i["value"]} {i["label"]}' for i in b['items'][:3]))
        elif k == 'action':
            t += [b.get('title', 'Needs you').upper()] + [f'  * {i["text"]}{cite_text(i)}' for i in b['items']]
        elif k == 'bars':
            fig += 1
            t.append(f'FIGURE {fig}. {b.get("title", "Pull requests per project this week")} (merged + open)')
            t += [f'  {x["name"]}: {x.get("merged", 0)} + {x.get("open", 0)}'
                  for x in sorted(b['rows'], key=lambda x: (-x.get('merged', 0), x['name']))]
        elif k == 'section':
            sec += 1
            t += [f'{sec}. {b["title"].upper()}']
        elif k == 'project':
            t += [f'{b["name"]} ({b.get("status", "")}): {b["headline"]}'] + [f'  - {i["text"]}{cite_text(i)}' for i in b.get('changes', [])]
            if b.get('next'):
                t.append(f'  Next: {b["next"]}')
        elif k == 'list':
            t += [b.get('title') or ''] + [f'  - {i["text"]}{cite_text(i)}' for i in b['items']]
        elif k == 'table':
            t += [' | '.join(b['columns'])] + [' | '.join(map(str, row)) for row in b['rows']]
        elif k == 'quote':
            t.append(f'  "{b["text"]}"' + (f' [{b["source"]}]' if b.get('source') else ''))
        t.append('')
    if r.get('refs'):
        t += ['SOURCES'] + [f'  {x["n"]}. {x["text"]} {x["url"]}' for x in r['refs']]
    if r.get('note'):
        t += ['', r['note']]
    return '\n'.join(t) + '\n'


def self_test():
    r = {'period': 'Dec 2 to Dec 9', 'thesis': 'Two projects shipped.', 'blocks': [
        {'type': 'stats', 'items': [{'value': '8', 'label': 'merged'}, {'value': '2', 'label': 'repos'}]},
        {'type': 'action', 'items': [{'text': 'review', 'prs': [[3, 'https://e/3']]}]},
        {'type': 'bars', 'title': 'b led', 'rows': [{'name': 'a', 'merged': 3, 'open': 1}, {'name': 'b', 'merged': 5}]},
        {'type': 'section', 'title': 'Projects'},
        {'type': 'project', 'name': 'a', 'status': 'needs you', 'headline': 'h',
         'changes': [{'text': 'x', 'prs': [[1, 'https://e/1'], [2, 'https://e/2']]}], 'next': 'n'},
        {'type': 'list', 'title': 'X', 'items': [{'text': 'y', 'refs': [1]}]}],
        'refs': [{'n': 1, 'text': 'A post', 'url': 'https://e/p'}]}
    h, t = render_html(r), render_text(r)
    assert f'<a href="https://e/1" style="color:{GREEN};text-decoration:none">#1</a>, <a href="https://e/2"' in h, 'PR citations link out'
    assert h.index('>b<') < h.index('>a<'), 'figure ranks by merged'
    assert h.index(PINK_BG) < h.index('1. Projects'), 'what needs the person comes first, in pink'
    assert nice_max(5) == 5 and nice_max(30) == 30 and nice_max(26) == 30 and nice_max(11) == 20, 'axis ends on a round number'
    assert h.index('merged this week') < h.index('Figure 1.') and 'pull requests</td>' in h, 'legend and axis sit under the plot'
    assert '  - x [#1, #2]' in t and '  1. A post https://e/p' in t and '<' not in t, 'plain text keeps the citations'
    print('self-test ok: citations link, needs-you first, figure ranked with axis and legend below, plain text matches')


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
