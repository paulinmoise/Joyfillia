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
SOCAT = (r"(?i)^(?:(?:(?:tcp|udp|udplite|sctp|dccp)[46]?|openssl|ssl|proxy|socks4a?|socks5)(?:-connect|-sendto|-datagram)?"
         r":|ip[46]?-(?:sendto|datagram):|(?=[^:,]*[$`]))([^:,]+)")
_AWAY = r"(?!localhost|127\.0\.0\.1|0\.0\.0\.0|\[)"
_NO_LOGIN = r"(?![^/?#\s]*@)"  # what stands before an `@` is no host (`https://localhost:x@HOST/`, review 399)
URL = rf"://(?:(?>[^/?#\s]*@){_AWAY})?{_NO_LOGIN}\[?([^/:?#\]\s]+)"
URL_AWAY = rf"://(?>[^/?#\s]*@)?{_NO_LOGIN}{_AWAY}([^/:?#\s]+)"
INET = r"/inet[46]?/\w+/[^/\s]*/([^/\s\"']*)"
URL_OR_NAME = (r"^(?!-)([A-Za-z][A-Za-z0-9+.-]*://\S+|(?:localhost|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})"
               r"(?::\d+)?(?:/\S*)?)$")
"""Where a row's host is written, as a pattern: a word that is no switch, path or port; `host:port` (`openssl s_client
-connect`); a socat address of a connecting kind, or one made when it runs; an address with `://`, which a login in
front of this PC is not; the same, and no address of this PC; gawk's network file
(`/inet/tcp/0/HOST/80`; a host built in the program is ''); that or a name."""


WITH_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://\S+$")
HOSTLIKE = re.compile(r"^(localhost|[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(:\d+)?(/\S*)?$")
REMOTE_PATH = re.compile(r"^(?:[^@/\\:\s]+@)?([A-Za-z0-9][A-Za-z0-9.-]+):")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}
FILLED_IN = re.compile(r"(?s)[$`]|^(?=.*%[A-Za-z_]\w*%).*%(?![0-9A-Fa-f]{2})")  # when it runs; not `%C3%A9t%C3%A9`
"""How a word of a request is known: an address with `://`; one without; `user@host:path`; this PC; a part filled in."""


class Road(NamedTuple):
    sends: str                   # ALWAYS or MADE
    form: tuple[str, ...] = ()   # one of these words (any case) must be among its words: a verb or a switch; () any
    host: str = NAME             # where its host is written: a pattern whose group is the host
    blind: bool = False          # ALWAYS: a send even where no word holds a host (an upload whose address is unread)
    unless: str = r"(?!)"        # ALWAYS: a pattern of one word that makes it no send (`nc -l`: it listens)
    address: int | None = None   # MADE: which plain word after the form is the address; None: every word
    takes: tuple[str, ...] = ()  # the switches with a value. MADE: the next word, which is not the address; ALWAYS:
    #                              stuck to a short one, so its letters are not the form (`-oindex.iso` is no `-i`)
    value: str = ""              # ALWAYS: a pattern the value of its form must match; "": any, or none
    saved: tuple[str, ...] = ()  # MADE, no fixed address: the switches whose value only names where output is kept


ROADS: dict[str, tuple[Road, ...]] = {
    "telnet": (Road(ALWAYS),),
    **dict.fromkeys(("nc", "ncat", "netcat"), (Road(ALWAYS, blind=True, unless=r"--listen$|-[A-Za-z]*l"),)),
    **dict.fromkeys(("ftp", "lftp", "tftp"), (Road(ALWAYS, host=URL_OR_NAME, blind=True),)),
    "socat": (Road(ALWAYS, host=SOCAT),),
    "openssl": (Road(ALWAYS, form=("s_client",), host=CONNECT, blind=True),),
    "bitsadmin": (Road(ALWAYS, form=("/upload", "-upload"), host=URL, blind=True),),
    "start-bitstransfer": (  # the word alone; and any kind of transfer but a download, by its name or its number
        Road(ALWAYS, form=("upload",), host=URL, blind=True),
        Road(ALWAYS, form=("-transfertype", "-transfertyp", "-transferty", "-transfert"), host=URL, blind=True,
             value=r"(?i)(?!(?:download|0)$)")),
    **dict.fromkeys(("awk", "gawk"), (Road(ALWAYS, host=INET, unless=r"(?s).*/inet[46]?/\w+/[^/\s]*/0/"),)),
    "aria2c": (Road(MADE, saved=("-d", "--dir", "-o", "--out", "-l", "--log")),
               Road(ALWAYS, form=("-i", "--input-file"), host=URL_AWAY, blind=True,
                    takes=tuple(f"-{one}" for one in "adjklmostuxMOTU"))),
    "nmap": (Road(MADE, saved=("-oN", "-oX", "-oG", "-oA", "-oS")),),
    "getent": (Road(MADE, form=("hosts", "ahosts", "ahostsv4", "ahostsv6")),),
    "certutil": (Road(ALWAYS, form=("-urlcache", "/urlcache"), host=URL, blind=True),),
    "git": (Road(MADE, form=("clone",), address=0, takes=(
                "--depth", "-b", "--branch", "-o", "--origin", "-c", "--config", "--reference", "--reference-if-able",
                "-j", "--jobs", "--filter", "--shallow-since", "--shallow-exclude", "--template", "-u", "--upload-pack",
                "--separate-git-dir", "--server-option", "--bundle-uri", "--revision", "--ref-format")),
            Road(MADE, form=("fetch", "pull", "ls-remote")),  # a ref name reaches the server too (brief 354)
            Road(MADE, form=("remote",), address=2, takes=("-t", "-m")),
            Road(MADE, form=("submodule",), address=1, takes=("-b", "--branch", "--name", "--reference", "--depth"))),
    **dict.fromkeys(("ping", "nslookup", "dig", "drill", "host", "resolve-dnsname", "tracert", "traceroute", "pathping",
                     "test-connection", "test-netconnection", "tnc"), (Road(MADE),)),
}
"""Programs that reach the network beside the requests (`outside._REQUESTERS`, whose every sent word is an address)
and the rules of `outside._other`. `git remote add NAME URL`: the URL is the third plain word after `remote`. A row
with no fixed address reads every word after its form, switches and their glued values too (`ping -p$K`)."""


class Switches(NamedTuple):
    """How one request program's switches are read (`outside._switched`), each as typed, long or short. A switch named
    in any field takes a value: the next word, `--name=value`, or glued in a bundle (`-qO-`, `-U"$K"`). `values`: the
    ones whose value is sent and that need no other field. An unknown `--name=value` is sent too."""

    values: tuple[str, ...]
    method: tuple[str, ...] = ()
    data: tuple[str, ...] = ()       # the body
    url: tuple[str, ...] = ()
    saved: tuple[str, ...] = ()      # only names where the answer is kept, on this PC: never sent
    through: tuple[str, ...] = ()    # a proxy, or another address than the URL names: a local address is no proof
    unread: tuple[str, ...] = ()     # a file holding what is sent or asked for
    unread_at: tuple[str, ...] = ()  # the same when its value starts with `@` (`-H @file`)
    aside: tuple[str, ...] = ()      # set: every loose word is an address but the one after these, whose value it is
    fed: bool = False                # what it is fed (a pipe, `<`) is the body, whatever the method (brief 357)
    unfed: tuple[str, ...] = ()      # the switches that leave what it is fed unread; `--no-…` takes one back
    settings: tuple[str, ...] = ()   # its value `name=value` is read as the switch `--name=value` (brief 357)


CURL = Switches(
    values=("--header", "--user", "--user-agent", "--referer", "--cookie", "--max-time", "--connect-timeout", "--retry",
            "--cacert", "--cert", "--key", "--range", "--oauth2-bearer", "--proxy-user",
            *(f"-{one}" for one in "uAebmErCYyzQtPU")),
    method=("--request", "-X"),
    data=("--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json", "--form",
          "--form-string", "--upload-file", "-d", "-F", "-T"),
    url=("--url",),
    saved=("-o", "--output", "-D", "--dump-header", "-c", "--cookie-jar", "--output-dir", "--trace", "--trace-ascii",
           "--stderr", "--etag-save", "--libcurl", "-w", "--write-out"),
    through=("-x", "--proxy", "--resolve", "--connect-to", "--preproxy", "--socks4", "--socks4a", "--socks5",
             "--socks5-hostname", "--config", "-K"),  # a file may name any address, also beside a local one
    unread=("--config", "-K"), unread_at=("--header", "-H"),
    # A switch that is not here counts its value as an address, so it asks beside a local one: left out on purpose are
    # those that reach elsewhere (`--doh-url`, `--dns-servers`, `--ipfs-gateway`, `--proxy1.0`).
    aside=tuple(f"--{one}" for one in (
        "abstract-unix-socket alt-svc aws-sigv4 capath cert-type ciphers continue-at create-file-mode crlfile curves "
        "delegation dns-interface dns-ipv4-addr dns-ipv6-addr ech egd-file engine etag-compare expect100-timeout "
        "ftp-account ftp-alternative-to-user ftp-method ftp-port ftp-ssl-ccc-mode happy-eyeballs-timeout-ms "
        "haproxy-clientip hostpubmd5 hostpubsha256 hsts interface ip-tos keepalive-cnt keepalive-time key-type krb "
        "limit-rate local-port login-options mail-auth mail-from mail-rcpt max-filesize max-redirs netrc-file noproxy "
        "parallel-max pass pinnedpubkey proto proto-default proto-redir proxy-cacert proxy-capath proxy-cert "
        "proxy-cert-type proxy-ciphers proxy-crlfile proxy-header proxy-key proxy-key-type proxy-pass "
        "proxy-pinnedpubkey proxy-service-name proxy-tls13-ciphers proxy-tlsauthtype proxy-tlspassword proxy-tlsuser "
        "pubkey quote random-file rate request-target retry-delay retry-max-time sasl-authzid service-name "
        "socks5-gssapi-service speed-limit speed-time telnet-option tftp-blksize time-cond tls-max tls13-ciphers "
        "tlsauthtype tlspassword tlsuser trace-config unix-socket url-query variable vlan-priority").split()),
)
WGET = Switches(
    values=("--header", "--user", "--password", "--user-agent", "--referer", "--http-user", "--http-password",
            "--proxy-user", "--proxy-password", "--load-cookies", "--tries", "--timeout", "--wait", "--level",
            "--accept", "--reject", "--domains", "--include-directories", "--exclude-directories", "--quota",
            "--limit-rate", "--base", "--execute", "--config", "--bind-address", "--ca-certificate", "--certificate",
            "--private-key", *(f"-{one}" for one in "UtTwlARDIXQBe")),
    method=("--method",), data=("--post-data", "--post-file", "--body-data", "--body-file"),
    saved=("-O", "--output-document", "-o", "--output-file", "-a", "--append-output", "-P", "--directory-prefix",
           "--save-cookies", "--warc-file", "--rejected-log"),
    through=("--http-proxy", "--https-proxy", "--ftp-proxy", "-i", "--input-file", "--input"),
    unread=("-i", "--input-file", "--input"),
    aside=tuple(f"--{one}" for one in (  # as curl's
        "accept-regex bind-dns-address ca-directory certificate-type ciphers compression connect-timeout crl-file "
        "cut-dirs default-page dns-timeout egd-file exclude-domains follow-tags ftp-password ftp-user hsts-file "
        "ignore-tags local-encoding max-redirect pinnedpubkey prefer-family private-key-type progress random-file "
        "read-timeout regex-type reject-regex remote-encoding report-speed restrict-file-names retry-on-http-error "
        "secure-protocol start-pos use-askpass waitretry warc-dedup warc-header warc-max-size warc-tempdir").split()),
    settings=("-e", "--execute"),  # the proxies and `--input` are names of settings (`-e http_proxy=…`, `-e input=…`)
)
HTTPIE = Switches(  # also xh, which reads the same
    values=("--auth", "-a", "--auth-type", "-A", "--session", "--session-read-only", "--cert", "--cert-key",
            "--cert-key-pass", "--verify", "--ssl", "--ciphers", "--timeout", "--max-redirects", "--max-headers",
            "--pretty", "--style", "-s", "--print", "-p", "--format-options", "--response-charset", "--response-mime",
            "--boundary", "--default-scheme", "--history-print", "-P", "--bearer"),
    saved=("--output", "-o"), through=("--proxy",), fed=True, unfed=("--ignore-stdin", "-I"),
)
HTTPIE_BODY = re.compile(r"[^:=@\\]*(?:\\|:=|=(?!=)|@|:@|==@)")
"""An item of httpie's that is a body, or is read from a file, by its first separator: `a=b`, `a:=1`, `f@file`,
`Header:@file`; not `Header:v` or `q==v`. One with a `\\` in its name counts as one."""
FEEDS = frozenset({"socat"})
"""Programs that feed the command they run."""
UNQUOTES = frozenset({"cmd", "start"})
"""Programs whose line another shell reads by its own quotes: any `<` in it may be an arrow (cmd: `'<.env '`)."""
POWERSHELL_SAVED_TO = ("-outfile", "-sessionvariable")
"""A request's switches that only name where its answer is kept, on this PC: their value is never what is sent."""
STREAMED = ("telnet://",)
"""Addresses a request sends what it is fed to, with no switch that says so (`curl telnet://host:80 < .env`)."""
PROXY_SET = re.compile(r"(?i)(?<![\w-])(?:https?|all|ftp)_proxy\s*=")
"""A line that sets where requests go through (`http_proxy=… curl`, `export HTTPS_PROXY=…`, `wget -e http_proxy=…`)."""

SENDING = {"POST", "PUT", "PATCH", "DELETE"}
METHODS = SENDING | {"GET", "HEAD", "OPTIONS"}
POWERSHELL_DATA = ("-body", "-infile", "-form")
POWERSHELL_VALUE = ("-headers", "-contenttype", "-outfile", "-useragent", "-credential", "-timeoutsec",
                    "-sessionvariable", "-websession", "-proxy", "-authentication", "-token")

GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
GH_ACTIONS = {"create", "comment", "merge", "close", "reopen", "edit", "delete", "upload", "review", "set", "run",
              "rerun", "cancel", "enable", "disable", "sync", "fork"}
GH_API_FIELDS = ("-f", "-F", "--field", "--raw-field", "--input")
GH_API = Switches(values=(*GH_API_FIELDS, "-H", "--header", "-q", "--jq", "-t", "--template", "-p", "--preview", "--hostname",
                          "--cache"), method=("-X", "--method"))
GH_API_TAKES = frozenset({*GH_API.values, *GH_API.method})
"""`gh api`'s switches with a value, which may be stuck to a short one (`-XPOST`, `-Fq=@file`)."""
GH_API_SENDS = re.compile(r"--input |(?:-F|--field) .*=@|(?:-X|--method) (?:(?i:POST|PUT|PATCH|DELETE)$|.*[$`])")
"""A switch and its value that send whatever else is written: a body, a field read from a file, a method that writes or is filled in.
Beside a method that reads, a field written out is a search (`-X GET -f q=word`)."""
MAILERS = {"mail", "mailx", "sendmail", "mutt", "send-mailmessage"}
SSH_VALUE_FLAGS = set("-b -c -D -E -e -F -I -i -J -L -l -m -O -o -p -Q -R -S -W -w -B".split())
PUBLISHERS = {"npm": "publish", "pnpm": "publish", "yarn": "publish", "bun": "publish", "cargo": "publish",
              "twine": "upload", "docker": "push", "podman": "push", "gem": "push"}
WITH_A_VERB = {"git", "gh", "aws", "rclone", *PUBLISHERS}  # what they do is their first word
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
