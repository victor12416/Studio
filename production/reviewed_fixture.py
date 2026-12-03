#!/usr/bin/env python3
"""Make renderer input from an exact independently reviewed TEST_ONLY script."""
import argparse
import json
import re
import urllib.request
from pathlib import Path
from urllib.parse import quote

REPO = "victor12416/Studio"
OWNER_ID = 35699953
REPO_ID = 1457594443
REPLAY = (12, "723912d2c1dfea4eb24a533be3ec055017daf390", 6974520566)
API = f"https://api.github.com/repos/{REPO}"
RAW = f"https://raw.githubusercontent.com/{REPO}"

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Studio-test-render/1"})
    with urllib.request.urlopen(request, timeout=20) as f:
        body = f.read(1024 * 1024 + 1)
    require(len(body) <= 1024 * 1024, "Unexpectedly large response")
    return body.decode("utf-8")

def check(pr, comment, number, sha, review_id):
    require(pr["number"] == number and pr["state"] == "open", "Not an open source PR")
    head = pr["head"]
    require(pr["base"]["repo"]["id"] == REPO_ID and head["repo"]["id"] == REPO_ID, "Not a same-repository PR")
    require(head["sha"] == sha and pr["user"]["id"] == OWNER_ID, "Head or author mismatch")
    require(head["ref"].startswith(("studio-test-worker/scriptwriter/", "studio-test-worker/script-revision/")), "Not a script worker branch")
    legacy = (number, sha, review_id) == REPLAY
    require(pr["title"].startswith("STUDIO-DRYRUN-SCRIPT-REVIEW-") or
            (legacy and "SCRIPT-QC-001" in pr["title"]), "Not an eligible script review")
    require("TEST_ONLY" in pr["title"] and "TEST_ONLY" in pr["body"], "Not explicitly synthetic")
    require(comment["id"] == review_id and comment["user"]["id"] == OWNER_ID, "Unexpected review author or ID")
    require(comment["issue_url"] == f"{API}/issues/{number}", "Review not attached to this PR")
    body = comment["body"]
    require(re.search(r"(?m)^\*\*Decision:\s*PASS_TEST\*\*\s*$", body), "No explicit independent PASS_TEST")
    key = f"STUDIO-UNIVERSAL-REVIEW:{REPO}#{number}:{sha}:script"
    require(key in body, "Review key does not bind to exact script SHA")

def convert(script, captions):
    title = re.search(r"(?m)^# TEST_ONLY\s+—\s+([^\n—]{1,65})\s+—\s+", script)
    require(title, "Missing title")
    match = re.search(r"(?ms)^## Continuous voiceover[^\n]*\n\s*(.+?)\n\s*## ", script)
    require(match, "Missing canonical voiceover section")
    narration = " ".join(match[1].split())
    rows = re.findall(r"(?m)^\|\s*(\d+)\s*\|[^|\n]+\|\s*([^|\n]+?)\s*\|\s*$", captions)
    cues = [line for _, line in rows]
    require(12 <= len(cues) <= 48 and [int(i) for i, _ in rows] == list(range(1,len(cues)+1)), "Caption numbering missing or out of order")
    require(85 <= len(narration.split()) <= 180 and " ".join(cues) == narration, "Captions differ from the approved script or word count is out of bounds")
    require(all(re.fullmatch(r"[A-Za-z0-9 .,?!'’\-:;]+", c) and len(c) <= 80 for c in cues), "Unsupported caption data")
    require(re.fullmatch(r"[A-Za-z0-9 !?'’\-]+",title[1].strip()), "Unsupported title")
    return {"test_only": True, "title": title[1].strip(), "narration": narration, "cues": cues}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("number", type=int)
    p.add_argument("sha")
    p.add_argument("review_id", type=int)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    require(a.number > 0 and a.review_id > 0 and re.fullmatch(r"[0-9a-f]{40}",a.sha), "Invalid immutable identifiers")
    pr_url = f"{API}/pulls/{a.number}"
    comment_url = f"{API}/issues/comments/{a.review_id}"
    pr, comment = map(lambda url: json.loads(fetch(url)), (pr_url, comment_url))
    check(pr,comment,a.number,a.sha,a.review_id)
    files = json.loads(fetch(pr_url + "/files?per_page=50"))
    require(len(files) == 2, "Expected exactly two reviewed files")
    names = {x["filename"] for x in files if x["status"] in {"added","modified"}}
    scripts = [x for x in names if re.fullmatch(r"testing/STUDIO-DRYRUN-[A-Z0-9-]+/script-TEST_ONLY\.md", x)]
    require(len(scripts) == 1, "Expected one correctly routed script")
    script = scripts[0]
    captions = script.rsplit("/",1)[0] + "/caption-plan-TEST_ONLY.md"
    require(captions in names, "Expected matching caption plan")
    content = [fetch(f"{RAW}/{a.sha}/{quote(path)}") for path in (script,captions)]
    result = convert(*content)
    check(json.loads(fetch(pr_url)),json.loads(fetch(comment_url)),a.number,a.sha,a.review_id)
    result["source"] = {"repository": REPO,"script_pr": a.number,"script_sha": a.sha,"review_comment": comment["html_url"]}
    a.output.write_text(json.dumps(result,ensure_ascii=False) + "\n",encoding="utf-8")

if __name__ == "__main__":
    main()
