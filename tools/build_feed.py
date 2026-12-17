#!/usr/bin/env python3
"""Erzeugt feed.xml aus episodes.json.

Aufruf: python3 tools/build_feed.py <repo-ordner>

episodes.json: Liste von Einträgen mit
  guid, file (Dateiname in episodes/), title, description,
  pubdate (Unix-Sekunden oder ISO-8601 mit Zeitzone).
bytes und seconds werden aus der MP3 ermittelt (ffprobe) und zurückgeschrieben.
"""
import datetime as dt, email.utils, json, os, subprocess, sys
from xml.sax.saxutils import escape

BASE = "https://jeickmann.github.io/zwischen-den-zeilen"
TITLE = "Zwischen den Zeilen – Schreibtipps für junge Autorinnen"
DESC = ("Lotte, erfahrene Autorin, und Juna, die gerade selbst an einem Buch schreibt, "
        "sprechen über das Handwerk des Bücherschreibens: Ideen, Figuren, Aufbau, Spannung, "
        "Überarbeiten und Dranbleiben. Mit echten Geschichten von Autorinnen und Autoren und "
        "einem Schreibimpuls in jeder Folge.")


def to_epoch(v):
    if isinstance(v, (int, float)):
        return int(v)
    return int(dt.datetime.fromisoformat(v).timestamp())


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return round(float(out.stdout.strip()))


def main(repo):
    ep_path = os.path.join(repo, "episodes.json")
    eps = json.load(open(ep_path, encoding="utf-8"))
    for e in eps:
        mp3 = os.path.join(repo, "episodes", e["file"])
        e["bytes"] = os.path.getsize(mp3)
        e["seconds"] = duration(mp3)
        e["pubdate"] = to_epoch(e["pubdate"])
        e.setdefault("guid", os.path.splitext(e["file"])[0])
    json.dump(eps, open(ep_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    x = escape
    items = []
    for e in sorted(eps, key=lambda e: e["pubdate"], reverse=True):
        items.append(f"""    <item>
      <title>{x(e['title'])}</title>
      <description>{x(e['description'])}</description>
      <itunes:summary>{x(e['description'])}</itunes:summary>
      <enclosure url="{BASE}/episodes/{x(e['file'])}" length="{e['bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{x(e['guid'])}</guid>
      <pubDate>{email.utils.formatdate(e['pubdate'], usegmt=True)}</pubDate>
      <itunes:duration>{e['seconds']}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{x(TITLE)}</title>
    <link>{BASE}/</link>
    <atom:link href="{BASE}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>de-DE</language>
    <description>{x(DESC)}</description>
    <itunes:summary>{x(DESC)}</itunes:summary>
    <itunes:author>Zwischen den Zeilen</itunes:author>
    <itunes:image href="{BASE}/cover.jpg"/>
    <itunes:category text="Kids &amp; Family"/>
    <itunes:category text="Arts"><itunes:category text="Books"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
{chr(10).join(items)}
  </channel>
</rss>
"""
    open(os.path.join(repo, "feed.xml"), "w", encoding="utf-8").write(feed)
    print(f"feed.xml mit {len(eps)} Folge(n) geschrieben")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
