#!/usr/bin/env python3
"""Look for dead links in the guides.

  python3 -I check_links.py [folder-or-file ...]      default: the folder that holds the skills
  python3 -I check_links.py --list                    only print the links

Fails (exit 1) only for a page that is gone: 404, 410 or a name that no longer exists. A site that refuses scripts (403),
is busy, slow or has a bad certificate is listed for a person to open, because many archives block computers abroad.
Addresses with a placeholder (<id>, ..., …) and the base address of an API (/api, /mcp) are skipped: they are not pages.
"""
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LINK = re.compile(r"https?://[^\s`\"'|«»]+")
SKIP = {"node_modules", ".git", "dist", "docs", "books", "extra", "site"}


def links(paths):
    found = {}
    for path in paths:
        files = [path] if os.path.isfile(path) else [os.path.join(d, f) for d, dirs, fs in os.walk(path)
                                                     if not dirs.__setitem__(slice(None), [x for x in dirs if x not in SKIP]) for f in fs if f.endswith(".md")]
        for f in files:
            for n, line in enumerate(open(f, encoding="utf-8"), 1):
                for url in LINK.findall(line):
                    while url and (url[-1] in ".,;:*" or url[-1] == ")" and url.count(")") > url.count("(")):
                        url = url[:-1]
                    host = re.sub(r"https?://([^/:?#]*).*", r"\1", url)
                    if "." in host and "example" not in host and not re.search(r"[<>{}…\\]|\.\.\.|localhost|/(?:api|mcp)$", url):
                        found.setdefault(url, f"{os.path.relpath(f)}:{n}")
    return found


def state(url):
    """('ok' | 'gone' | 'look', what happened)"""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)", "Accept": "*/*"})
    why = ""
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return "ok", str(r.status)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return "gone", str(e.code)
            why = str(e.code)
        except (OSError, ValueError) as e:
            reason = getattr(e, "reason", e)
            if isinstance(reason, ssl.SSLCertVerificationError):
                return "look", "bad certificate"
            if isinstance(reason, socket.gaierror) and attempt:
                # no network at all is not a dead link
                try:
                    socket.getaddrinfo("github.com", 443)
                    return "gone", "the name does not exist"
                except OSError:
                    sys.exit("no internet connection")
            why = str(reason)
        except Exception as e:     # a broken answer from the server
            why = repr(e)
        time.sleep(3)
    return "look", why


def main():
    paths = [a for a in sys.argv[1:] if not a.startswith("-")] or [os.path.dirname(os.path.dirname(HERE))]
    found = links(paths)
    if "--list" in sys.argv:
        return print("\n".join(f"{u}  ({w})" for u, w in found.items()))
    gone = 0
    for url, where in found.items():
        kind, why = state(url)
        gone += kind == "gone"
        if kind != "ok":
            print(f"{'DEAD ' if kind == 'gone' else 'look '} {url}  {why}  ({where})", flush=True)
        time.sleep(0.5)
    print(f"{len(found)} links, {gone} dead")
    sys.exit(1 if gone else 0)


if __name__ == "__main__":
    main()
