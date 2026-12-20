"""The table of programs and tools that reach outside this PC, as rows of data and nothing else (brief 351). Read by
`outside.py` alone, which owns "is this a send" and its card; nothing here judges. A program is added in one line.

A list trails (ledger, 16 and 17 December 2026): a program no row names still sends with no card. What stays open is
in known issues ("Sends and rewrites the guard has never asked about").
"""

from __future__ import annotations

import re
from typing import NamedTuple

ALWAYS, MADE = "always", "made"
"""How a program in `ROADS` sends. ALWAYS: whenever it is used, to any host that is not this PC. MADE: only when an
address it is given holds a part filled in when the command runs (`$(cat .env)`, `$KEY`, a backtick)."""
NAME = r"^(?!\d{1,5}$)([^-/<>\s][^\s<>]*)$"
CONNECT = r"^([^-:/][^:/]*):\w+$"
SOCAT = (r"(?i)^(?:(?:tcp[46]?|udp[46]?|openssl|ssl|proxy|socks4a?|socks5|sctp|dccp)(?:-connect|-sendto|-datagram)?"
         r":|(?=[^:,]*[$`]))([^:,]+)")
URL = r"://\[?([^/:?#\]\s]+)"
URL_OR_NAME = (r"^(?!-)([A-Za-z][A-Za-z0-9+.-]*://\S+|(?:localhost|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})"
               r"(?::\d+)?(?:/\S*)?)$")
"""Where a row's host is written, as a pattern: a word that is no switch, path or port; `host:port` (`openssl s_client
-connect`); a socat address of a connecting kind, or one made when it runs; an address with `://`; that or a name."""


class Road(NamedTuple):
    sends: str                   # ALWAYS or MADE
    form: tuple[str, ...] = ()   # one of these words (any case) must be among its words: a verb or a switch; () any
    host: str = NAME             # where its host is written: a pattern whose group is the host
    blind: bool = False          # ALWAYS: a send even where no word holds a host (an upload whose address is unread)
    unless: str = r"(?!)"        # ALWAYS: a pattern of one word that makes it no send (`nc -l`: it listens)
    address: int | None = None   # MADE: which plain word after the form is the address; None: every plain word
    takes: tuple[str, ...] = ()  # MADE: the switches whose value is the next word, so that word is not the address


ROADS: dict[str, tuple[Road, ...]] = {
    "telnet": (Road(ALWAYS),),
    **dict.fromkeys(("nc", "ncat", "netcat"), (Road(ALWAYS, blind=True, unless=r"--listen$|-[A-Za-z]*l"),)),
    **dict.fromkeys(("ftp", "lftp", "tftp"), (Road(ALWAYS, host=URL_OR_NAME, blind=True),)),
    "socat": (Road(ALWAYS, host=SOCAT),),
    "openssl": (Road(ALWAYS, form=("s_client",), host=CONNECT, blind=True),),
    "bitsadmin": (Road(ALWAYS, form=("/upload",), host=URL, blind=True),),
    "certutil": (Road(ALWAYS, form=("-urlcache", "/urlcache"), host=URL, blind=True),),
    "git": (Road(MADE, form=("clone",), address=0, takes=(
                "--depth", "-b", "--branch", "-o", "--origin", "-c", "--config", "--reference", "--reference-if-able",
                "-j", "--jobs", "--filter", "--shallow-since", "--shallow-exclude", "--template", "-u", "--upload-pack",
                "--separate-git-dir", "--server-option", "--bundle-uri", "--revision", "--ref-format")),
            Road(MADE, form=("fetch", "pull", "ls-remote"), address=0, takes=(
                "--depth", "--deepen", "--shallow-since", "--shallow-exclude", "-j", "--jobs", "--filter", "--refmap",
                "--upload-pack", "-o", "--server-option", "--negotiation-tip", "-s", "--strategy", "-X", "--sort")),
            Road(MADE, form=("remote",), address=2, takes=("-t", "-m")),
            Road(MADE, form=("submodule",), address=1, takes=("-b", "--branch", "--name", "--reference", "--depth"))),
    **dict.fromkeys(("ping", "nslookup", "dig", "host", "resolve-dnsname", "tracert", "traceroute", "pathping",
                     "test-connection", "test-netconnection", "tnc"), (Road(MADE),)),
}
"""Programs that reach the network beside the requests (`outside._REQUESTERS`, whose every sent word is an address)
and the rules of `outside._other`. `git remote add NAME URL`: the URL is the third plain word after `remote`."""

SAVED_TO = {
    "curl": ("-o", "--output", "-D", "--dump-header", "-c", "--cookie-jar", "--output-dir", "--trace", "--trace-ascii",
             "--stderr", "--etag-save", "--libcurl", "-w", "--write-out"),
    "wget": ("-O", "--output-document", "-o", "--output-file", "-a", "--append-output", "-P", "--directory-prefix"),
    "powershell": ("-outfile", "-sessionvariable"),
}
"""A request's switches that only name where its answer is kept, on this PC: their value is never what is sent."""

SENDING = {"POST", "PUT", "PATCH", "DELETE"}
METHODS = SENDING | {"GET", "HEAD", "OPTIONS"}
CURL_DATA_LONG = ("--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json", "--form",
                  "--form-string", "--upload-file")
CURL_VALUE_LONG = ("--header", "--output", "--user", "--user-agent", "--referer", "--cookie", "--cookie-jar",
                   "--max-time", "--connect-timeout", "--proxy", "--retry", "--cacert", "--cert", "--key",
                   "--write-out", "--dump-header", "--range", "--config", "--resolve", "--oauth2-bearer",
                   "--connect-to", "--proxy-user", "--preproxy", "--socks4", "--socks4a", "--socks5",
                   "--socks5-hostname")
CURL_THROUGH = ("--proxy", "--resolve", "--connect-to", "--preproxy", "--socks4", "--socks4a", "--socks5",
                "--socks5-hostname")
CURL_VALUE_SHORT = "oHuAebcwxmKEDrCYyzQtPU"
WGET_DATA = ("--post-data", "--post-file", "--body-data", "--body-file")
WGET_VALUE = ("--header", "--output-document", "--output-file", "--user", "--password", "--user-agent", "--tries",
              "--timeout", "-O", "-o", "-U", "-t", "-T", "-P")
POWERSHELL_DATA = ("-body", "-infile", "-form")
POWERSHELL_VALUE = ("-headers", "-contenttype", "-outfile", "-useragent", "-credential", "-timeoutsec",
                    "-sessionvariable", "-websession", "-proxy", "-authentication", "-token")

GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
GH_ACTIONS = {"create", "comment", "merge", "close", "reopen", "edit", "delete", "upload", "review", "set", "run",
              "rerun", "cancel", "enable", "disable", "sync", "fork"}
GH_API_FIELDS = ("-f", "-F", "--field", "--raw-field", "--input")
MAILERS = {"mail", "mailx", "sendmail", "mutt", "send-mailmessage"}
SSH_VALUE_FLAGS = set("-b -c -D -E -e -F -I -i -J -L -l -m -O -o -p -Q -R -S -W -w -B".split())
PUBLISHERS = {"npm": "publish", "pnpm": "publish", "yarn": "publish", "bun": "publish", "cargo": "publish",
              "twine": "upload", "docker": "push", "podman": "push", "gem": "push"}
RCLONE_REMOTE = re.compile(r"^([A-Za-z0-9_-]{2,}):")  # two letters at least: `C:` is a drive
RCLONE_SENDS = {"copy", "sync", "move", "copyto", "moveto", "bisync"}

# Tools that send by their name, and the words of what they send.
MAIL_ACTIONS = {"send", "reply", "reply-all", "forward"}
MESSAGE_TOOLS = {"discord", "discord_admin", "feishu_drive_reply_comment", "feishu_drive_add_comment", "a2a_call",
                 "a2a_orchestrate", "meet_say"}
ACTION_TOOLS = {"discord", "discord_admin"}
READING = ("list", "get", "read", "search", "fetch")
INSIDE_DELIVERY = {"", "local", "origin"}
TO_KEYS = ("to", "channel_id", "channel", "recipient", "recipients", "chat_id", "user_id", "target", "agent", "url")
BODY_KEYS = ("text", "body", "content", "message", "html", "prompt")
