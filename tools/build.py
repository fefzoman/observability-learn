"""Build the offline site from curriculum rows and authored HTML fragments."""
import argparse
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = {"OBS01", "OBS02", "OBS03", "OBS05", "OBS18"}
GROUPS = {1: "Measure the service", 7: "Operate the signals", 15: "Diagnose and design"}


def curriculum():
    return [tuple(field.strip() for field in line.strip("|").split("|"))
            for line in (ROOT / "CURRICULUM.md").read_text().splitlines()
            if re.match(r"^\| OBS\d{2} \|", line)]


def build():
    lessons = curriculum()
    ids = [row[0] for row in lessons]
    intensive = sorted((row for row in lessons if row[1] != "+"), key=lambda row: int(row[1]))
    week_ids = [row[0] for row in intensive]
    topics = {id_: topic for id_, _, topic, _ in lessons}
    articles, contents = [], []

    def navigation(order, id_, mode, label):
        if id_ not in order:
            return f'<nav class="lesson-nav" data-route="{mode}" aria-label="{label}" hidden><a href="#weeks">Return to intensive weeks</a></nav>'
        i = order.index(id_)
        prev = f'<a rel="prev" href="#{order[i-1]}">← Previous</a>' if i else '<a rel="prev" href="#home">← Overview</a>'
        next_ = f'<a rel="next" href="#{order[i+1]}">Next: {escape(topics[order[i+1]])} →</a>' if i + 1 < len(order) else '<a rel="next" href="#capstone">Next: integrated incident →</a>'
        hidden = " hidden" if mode == "intensive" else ""
        return f'<nav class="lesson-nav" data-route="{mode}" aria-label="{label}"{hidden}>{prev}<a href="#home">Course</a>{next_}</nav>'

    for i, (id_, week, topic, outcome) in enumerate(lessons):
        if i + 1 in GROUPS:
            contents.append(f'<li class="group">{GROUPS[i + 1]}</li>')
        label = f"Week {week}" if week != "+" else "+ Further study"
        contents.append(f'<li><a href="#{id_}"><span>{i + 1:02}</span>{escape(topic)}</a></li>')
        live = '' if id_ in FIXTURE else '<option value="live">Live, independently observed</option>'
        body = (ROOT / "lessons" / f"{id_}.html").read_text()
        articles.append(f'''<article id="{id_}" data-week="{week}" data-evidence="{"fixture" if id_ in FIXTURE else "live"}" aria-labelledby="{id_}-title">
<header class="hero"><p class="eyebrow">{id_} · {label}</p>
<h1 id="{id_}-title" tabindex="-1">{escape(topic)}</h1><p class="lede">{escape(outcome)}</p>
<nav class="jump" aria-label="In this lesson"><a href="#{id_}-lab">Experiment</a><a href="#{id_}-assessment">Transfer</a><a href="#{id_}-progress" class="record" hidden>Record evidence</a></nav></header>
{body}
<form id="{id_}-progress" class="tracker" hidden>
<h2>Record evidence</h2>
<label>Notes <textarea name="notes" rows="4" maxlength="8000"></textarea></label>
<label>Lab evidence <select name="lab"><option value="pending">Not run</option><option value="simulated">Simulated / fixture</option>{live}</select></label>
<label><input type="checkbox" name="complete"> I can explain and reproduce this lesson</label>
</form>
{navigation(ids, id_, "full", "Full course order")}
{navigation(week_ids, id_, "intensive", "Intensive week order")}
</article>''')
    intensive_contents = []
    previous_week = None
    for id_, week, topic, _ in intensive:
        if week != previous_week:
            intensive_contents.append(f'<li class="group">Week {week}</li>')
        intensive_contents.append(f'<li><a href="#{id_}"><span>{id_[3:]}</span>{escape(topic)}</a></li>')
        previous_week = week
    week_index = []
    for week in ("5", "6", "8", "+"):
        links = [f'<li><span class="eyebrow">{id_[3:]}</span><div>'
                 f'<a href="#{id_}">{escape(topic)}</a><p>{escape(outcome)}</p>'
                 + (f'<p><a href="#{id_}-focus">Excerpt</a> · <a href="#{id_}-lab">Experiment</a> · '
                    f'<a href="#{id_}-stop">Stop and save evidence</a></p>' if w != "+" else "")
                 + '</div></li>'
                 for id_, w, topic, outcome in lessons if w == week]
        if links:
            label = f"Week {week}" if week != "+" else "Further study (+)"
            week_index.append(f'<h3>{label}</h3><ul class="week-lessons">{"".join(links)}</ul>')
    template = (ROOT / "assets" / "shell.html").read_text()
    return (template.replace("<!--CONTENTS-->", "\n".join(contents))
            .replace("<!--INTENSIVE-CONTENTS-->", "\n".join(intensive_contents))
            .replace("<!--WEEKS-->", "\n".join(week_index))
            .replace("<!--LESSONS-->", "\n".join(articles)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = ROOT / "index.html"
    result = build()
    if args.check:
        if not destination.exists() or destination.read_text() != result:
            parser.exit(1, "index.html is stale: run make build\n")
    else:
        destination.write_text(result)
