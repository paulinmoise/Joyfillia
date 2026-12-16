"""Which tool calls send something outside the Company, and what the Owner is shown of them."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import part

outside = part("outside")
classify, Send = outside.classify, outside.Send

AGENTMAIL_SEND = (
    'agentmail inboxes:messages send --inbox-id a@agentmail.to --to anna@example.com'
    ' --subject "Quote for 40 boxes" --text "Dear Anna, ..."'
)
AGENTMAIL_WEB = (
    'curl -X POST https://api.agentmail.to/v0/inboxes/a@agentmail.to/messages/send'
    ' -H "Authorization: Bearer $AGENTMAIL_API_KEY" -H "Content-Type: application/json"'
    """ -d '{"to":["anna@example.com"],"subject":"Quote","text":"Dear Anna"}'"""
)


def terminal(command) -> Send | None:
    return classify("terminal", {"command": command})


def same(text: str) -> str:
    return text


# ── email ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("command,to,subject", [
    (AGENTMAIL_SEND, "anna@example.com", "Quote for 40 boxes"),
    ("npx agentmail inboxes:messages reply --message-id m1 --text 'Thanks'", "", ""),
    ("agentmail inboxes:messages forward --message-id m1 --to=joe@example.com", "joe@example.com", ""),
    ("agentmail.cmd inboxes:messages reply-all --message-id m1 --text ok", "", ""),
    ("AGENTMAIL_API_KEY=abc npx -y agentmail inboxes:messages send --to a@b.co --subject Hi --html '<p>x</p>'", "a@b.co", "Hi"),
])
def test_an_agentmail_send_is_an_email_with_who_and_what(command, to, subject):
    send = terminal(command)

    assert (send.kind, send.to, send.subject) == ("email", to, subject)
    assert send.command == command


def test_the_text_of_an_agentmail_send_is_its_body():
    assert terminal(AGENTMAIL_SEND).body == "Dear Anna, ..."


@pytest.mark.parametrize("command", [
    "agentmail inboxes:messages list",
    "agentmail inboxes:list",
    "echo agentmail send",
    "cat notes-about-agentmail-send.txt",
    "agentmail --help",
])
def test_reading_mail_or_only_mentioning_it_is_not_a_send(command):
    assert terminal(command) is None


def test_an_email_sent_through_agentmails_web_address_is_an_email_with_who_and_what():
    send = terminal(AGENTMAIL_WEB)

    assert (send.kind, send.to, send.subject, send.body) == ("email", "anna@example.com", "Quote", "Dear Anna")
    assert terminal("curl https://api.agentmail.to/v0/inboxes/a@agentmail.to/messages") is None


def test_an_agentmail_web_send_whose_data_cannot_be_read_is_still_an_email():
    send = terminal("curl -X POST https://api.agentmail.to/v0/inboxes/a/messages/m1/reply -d @body.json")

    assert (send.kind, send.to, send.subject) == ("email", "", "")


def test_several_people_are_all_named():
    send = terminal(
        """curl -X POST https://api.agentmail.to/v0/inboxes/a/messages/send -d '{"to":["a@x.co","b@y.co"],"subject":"S","html":"<p>H</p>"}'"""
    )

    assert (send.to, send.body) == ("a@x.co, b@y.co", "<p>H</p>")


def test_an_email_tool_of_a_connected_app_is_an_email():
    send = classify("mcp__agentmail__send_message", {"to": "anna@example.com", "subject": "Quote", "text": "Dear Anna"})

    assert (send.kind, send.to, send.subject, send.body) == ("email", "anna@example.com", "Quote", "Dear Anna")


@pytest.mark.parametrize("command", ["mail -s Hello anna@example.com < note.txt", "sendmail anna@example.com", "Send-MailMessage -To anna@example.com -Subject Hi"])
def test_the_computers_own_mail_commands_are_an_email(command):
    assert terminal(command).kind == "email"


# ── web requests ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("command,host", [
    ('curl -X POST https://api.example.com/orders -d "{}"', "api.example.com"),
    ("curl https://hooks.example.com/x --data-binary @report.pdf", "hooks.example.com"),
    ('wget --post-data "a=1" https://example.com/form', "example.com"),
    ("Invoke-RestMethod -Uri https://example.com/api -Method Post -Body $b", "example.com"),
    ("cd out && curl -F file=@a.zip https://upload.example.com", "upload.example.com"),
    ("curl -sXPOST https://example.com/a", "example.com"),
    ("curl --request=DELETE https://example.com/item/4", "example.com"),
    ("curl --json '{\"a\":1}' https://example.com/api", "example.com"),
    ("curl -T report.pdf ftp://files.example.com/in/", "files.example.com"),
    ("irm https://example.com/api -Method PUT -InFile data.json", "example.com"),
    ("iwr -uri https://example.com/api -method post", "example.com"),
    ("http POST https://example.com/api name=frank", "example.com"),
    ("https example.com/api name=frank", "example.com"),
    ("curl.exe -d a=1 example.com/form", "example.com"),
    ('powershell -Command "Invoke-RestMethod -Uri https://example.com/api -Method Post -Body $b"', "example.com"),
    ("bash -c 'curl -d a=1 https://example.com/x'", "example.com"),
    ("cmd /c curl -d a=1 https://example.com/x", "example.com"),
    ("echo hello | curl -d @- https://example.com/x", "example.com"),
    ("ls\ncurl -d a=1 https://example.com/x", "example.com"),
])
def test_a_web_request_that_sends_data_is_a_send(command, host):
    send = terminal(command)

    assert (send.kind, send.to) == ("web", host)
    assert send.command == command


@pytest.mark.parametrize("command", [
    "curl https://example.com",
    "curl -s -o page.html https://example.com/a?b=1",
    "wget https://example.com/file.zip",
    'curl -X POST http://localhost:8642/api -d "{}"',
    "curl -d a=1 http://127.0.0.1:3000/x",
    "curl -d a=1 http://[::1]:3000/x",
    "Invoke-WebRequest https://example.com",
    "curl -X GET https://example.com/a",
    "curl -D headers.txt https://example.com",
    "curl -f https://example.com",
    "http GET https://example.com/api",
    "http https://example.com/api",
    "echo 'curl -d a=1 https://example.com'",
    "grep -r curl .",
    "",
])
def test_fetching_a_page_or_talking_to_this_pc_is_not_a_send(command):
    assert terminal(command) is None


@pytest.mark.parametrize("command,kind,to", [
    ("git push", "web", ""),
    ("git push origin main", "web", "origin"),
    ("git -C repo push --force upstream", "web", "upstream"),
    ("scp report.pdf anna@files.example.com:/in/", "web", "files.example.com"),
    ("rsync -av out/ backup@host.example.com:/srv/", "web", "host.example.com"),
    ("sftp anna@files.example.com", "web", "files.example.com"),
    ("gh pr create --title T --body B", "web", "github.com"),
    ("gh issue comment 4 --body hello", "web", "github.com"),
    ("gh release create v1", "web", "github.com"),
])
def test_pushing_code_or_copying_files_to_another_computer_is_a_send(command, kind, to):
    send = terminal(command)

    assert (send.kind, send.to) == (kind, to)


@pytest.mark.parametrize("command", ["git status", "git pull", "git log --grep push", "gh pr list", "gh issue view 4", "rsync -av out/ D:\\backup\\", "rsync -av a/ b/"])
def test_working_with_code_on_this_pc_is_not_a_send(command):
    assert terminal(command) is None


# ── chat tools, connected apps, schedules ────────────────────────────────────


def test_posting_to_an_outside_chat_tool_is_a_send_and_reading_it_is_not():
    send = classify("discord", {"action": "send_message", "channel_id": "123", "content": "hello team"})

    assert (send.kind, send.to, send.body) == ("message", "123", "hello team")
    assert classify("discord", {"action": "list_channels"}) is None
    assert classify("discord_admin", {"action": "get_member", "user_id": "9"}) is None
    assert classify("discord_admin", {"action": "ban_member", "user_id": "9"}).kind == "message"
    assert classify("discord", {}).kind == "message"
    for tool in ("feishu_drive_reply_comment", "feishu_drive_add_comment", "a2a_call", "a2a_orchestrate", "meet_say"):
        assert classify(tool, {"text": "hi"}).kind == "message"


def test_a_connected_apps_tool_is_a_send_when_its_name_says_so():
    assert classify("mcp__gmail__send_email", {"to": "a@b.co", "subject": "S", "body": "B"}).kind == "email"
    assert classify("mcp__gmail__search_threads", {"query": "x"}) is None
    assert classify("mcp__gmail__create_label", {"name": "Bills"}).kind == "tool"
    send = classify("connectors__slack__post_message", {"channel": "#general", "text": "hello"})
    assert (send.kind, send.to, send.body) == ("tool", "#general", "hello")
    assert classify("mcp__notion__notion-update-page", {"page_id": "p"}).kind == "tool"
    assert classify("mcp__files__read_file", {"path": "x"}) is None
    assert classify("mcp__drive__list_files", {}) is None


def test_a_schedule_that_delivers_somewhere_is_a_send():
    send = classify("cronjob_manage", {"action": "create", "prompt": "Daily report", "deliver": "telegram"})

    assert (send.kind, send.to) == ("message", "telegram")
    assert classify("cronjob_manage", {"action": "create", "prompt": "Daily report"}) is None
    assert classify("cronjob_manage", {"action": "create", "deliver": ""}) is None


@pytest.mark.parametrize("deliver", ["local", "origin", " Local "])
def test_a_schedule_that_reports_back_inside_the_company_is_not_a_send(deliver):
    assert classify("cronjob_manage", {"action": "create", "deliver": deliver}) is None


# ── what it cannot read ──────────────────────────────────────────────────────


@pytest.mark.parametrize("tool,args", [
    ("terminal", {}), ("terminal", {"command": None}), ("terminal", {"command": 42}), ("read_file", {"path": "x"}),
    ("", {}), ("discord", "not a dict"), (None, {}), (42, None), ("terminal", {"command": "curl -d 'unclosed https://example.com"}),
    ("mcp__x__send", None), ("cronjob_manage", {"deliver": 7}),
])
def test_a_call_it_cannot_read_never_raises(tool, args):
    classify(tool, args)


def test_a_tool_known_by_name_is_a_send_even_when_its_arguments_cannot_be_read():
    assert classify("discord", "not a dict").kind == "message"
    assert classify("mcp__x__send", None).kind == "tool"


def test_a_command_with_an_unclosed_quote_is_still_judged():
    assert terminal("curl -d 'unclosed https://example.com").kind == "web"


# ── what the Owner is shown ──────────────────────────────────────────────────


def test_each_send_gets_its_own_answer():
    assert outside.rule_key("t1") != outside.rule_key("t2")
    assert outside.rule_key("t1") == "joybot-send:t1"


def test_the_summary_is_one_line_saying_what_goes_where():
    assert outside.summary(terminal(AGENTMAIL_SEND)) == "Email to anna@example.com: Quote for 40 boxes"
    assert outside.summary(terminal("curl -d a=1 https://example.com/x")) == "Web request to example.com"
    assert outside.summary(classify("discord", {"action": "send_message", "channel_id": "123"})) == "Message to 123"
    assert outside.summary(classify("mcp__gmail__create_label", {})) == "mcp__gmail__create_label"
    assert outside.summary(terminal("npx agentmail inboxes:messages reply --message-id m1 --text hi")) == "Email"
    assert outside.summary(terminal("git push")) == "Web request"


def test_the_card_shows_who_the_subject_and_the_start_of_the_body_on_readable_lines():
    long_body = "Dear Anna, " + "x" * 900
    send = Send(kind="email", to="anna@example.com", subject="Quote", body=long_body, command="agentmail ...")

    lines = outside.card_text(send, same).split("\n")

    assert lines[0] == outside.CARD_MARK == "JoyBot: sending outside"
    assert lines[1] == "Email to anna@example.com"
    assert lines[2] == "Subject: Quote"
    assert lines[3].startswith("Dear Anna, xxx") and lines[3].endswith("…")
    assert len(lines[3]) == 601


def test_the_card_for_a_send_with_nothing_readable_shows_the_command():
    send = terminal("curl -d @body.json https://example.com/x")

    assert outside.card_text(send, same).split("\n") == [
        "JoyBot: sending outside", "Web request to example.com", "curl -d @body.json https://example.com/x",
    ]


def test_a_secret_in_what_is_sent_is_hidden_from_the_card_and_the_record():
    def redact(text: str) -> str:
        return text.replace("sk-live-123", "[hidden]")

    send = terminal('curl -X POST https://api.example.com/pay -H "Authorization: Bearer sk-live-123" -d "key=sk-live-123"')

    assert "sk-live-123" not in outside.card_text(send, redact)
    detail = outside.detail(send, redact)
    assert set(detail) == {"to", "subject", "body", "command"}
    assert all("sk-live-123" not in value for value in detail.values())
    assert "[hidden]" in detail["command"]
    assert "sk-live-123" not in outside.summary(send)
    # The send itself is not altered.
    assert "sk-live-123" in send.command


def test_a_redactor_that_fails_shows_nothing_rather_than_the_text():
    def broken(_text: str) -> str:
        raise RuntimeError("no redactor")

    send = terminal(AGENTMAIL_SEND)

    assert "Dear Anna" not in outside.card_text(send, broken)
    assert outside.detail(send, broken)["body"] == "[could not be checked for secrets]"


def test_a_very_long_body_is_cut_and_says_so():
    send = Send(kind="email", to="a@b.co", subject="S", body="y" * 50_000, command="c" * 50_000)

    detail = outside.detail(send, same)

    assert len(detail["body"]) == outside.BODY_MAX + 1 and detail["body"].endswith("…")
    assert len(detail["command"]) == outside.BODY_MAX + 1


def test_a_subject_with_a_line_break_stays_on_one_line_in_the_summary():
    send = Send(kind="email", to="a@b.co", subject="Quote\nfor 40\r\nboxes\tnow", body="", command="")

    assert outside.summary(send) == "Email to a@b.co: Quote for 40 boxes now"
    assert "\n" not in outside.card_text(send, same).split("\n", 2)[2].removeprefix("Subject: ")[:30]


def test_a_very_long_subject_is_cut_in_the_summary():
    send = Send(kind="email", to="a@b.co", subject="s" * 500, body="", command="")

    assert len(outside.summary(send)) == outside.SUMMARY_MAX and outside.summary(send).endswith("…")


def test_quotes_inside_quotes_are_read():
    send = terminal("""agentmail inboxes:messages send --to a@b.co --subject "He said \\"yes\\"" --text 'It\\'s "done"'""")

    assert send.subject == 'He said "yes"'


def test_everyone_an_email_goes_to_is_named_not_only_the_first_line():
    send = classify(
        "mcp__agentmail__send_message",
        {"to": ["anna@example.com"], "cc": ["ben@example.com", "di@example.com"], "bcc": "cy@example.com", "subject": "Quote", "text": "Dear Anna"},
    )

    assert send.to == "anna@example.com, cc ben@example.com, di@example.com, bcc cy@example.com"
    assert "cy@example.com" in outside.summary(send)


def test_a_hidden_copy_alone_is_still_named():
    assert classify("mcp__agentmail__send_message", {"bcc": ["cy@example.com"], "text": "x"}).to == "bcc cy@example.com"


def test_a_reply_says_who_it_goes_to_though_it_names_no_address():
    reply = classify("mcp__agentmail__reply_to_message", {"inboxId": "i", "messageId": "m1", "text": "Yes"})
    to_all = classify("mcp__agentmail__reply_to_message", {"inboxId": "i", "messageId": "m1", "text": "Yes", "replyAll": True})

    assert (reply.kind, reply.to) == ("email", "the sender of the message it answers")
    assert to_all.to == "everyone on the message it answers"
    assert classify("mcp__agentmail__reply_to_message", {"messageId": "m1", "reply_all": True, "cc": ["ben@example.com"]}).to == (
        "everyone on the message it answers, cc ben@example.com"
    )


def test_other_tools_of_a_connected_app_are_not_given_copies_they_do_not_have():
    assert classify("mcp__notion__create_page", {"to": "team", "cc": "x"}).to == "team"


# ── stage 7, phase 10: an Agent's publish is a send (brief 111) ──────────────


def test_an_agents_publish_is_a_send_that_says_what_goes_where():
    send = classify("publish_copy", {"workspace": "Launch week", "files": ["index.html", "css"], "title": "Our prices"})

    assert send is not None and send.kind == "publish"
    assert outside.summary(send) == "Publish a copy to a link anyone can open: Our prices"
    assert "Launch week" in send.body and "index.html, css" in send.body
    assert "keys and passwords" in send.body


def test_an_agents_publish_of_a_whole_folder_or_an_update_says_so():
    whole = classify("publish_copy", {"workspace": "Launch week", "title": "All"})
    update = classify("publish_copy", {"workspace": "Launch week", "title": "All", "link": "abc123"})

    assert outside.card_text(whole, same).splitlines()[1] == outside.PUBLISH_FOLDER_CARD
    assert outside.publish_shown_whole({"workspace": "Launch week", "title": "All"}) is False
    assert "abc123" in update.body and "Updates" in update.body


# Brief 140: an Agent's first publish read 'Updates the published link "" with 1 file or folder', under
# "JoyBot: sending outside". A publish is headed as one, and a link that holds no id is no link.


def test_an_agents_publish_card_is_headed_as_publishing_a_copy():
    card = card_of({"workspace": "Zz check", "files": ["notes.txt"], "title": "Notes"})

    assert card.splitlines()[0] == outside.PUBLISH_MARK == "JoyBot: publishing a copy"
    assert "A copy of 1 file or folder from Zz check: notes.txt." in card


@pytest.mark.parametrize("link", ['""', "''", "", "  ", '" "'], ids=["double-quotes", "single-quotes", "empty", "spaces", "quoted-space"])
def test_a_first_publish_with_a_link_that_holds_no_id_is_a_new_copy_not_an_update(link):
    args = {"workspace": "Zz check", "files": ["notes.txt"], "title": "Notes", "link": link}

    card = card_of(args)

    assert outside.publish_link(args) is None
    assert "Updates" not in card and '""' not in card
    assert "A copy of 1 file or folder from Zz check: notes.txt." in card


def test_an_update_names_its_link_on_the_card():
    args = {"workspace": "Zz check", "files": ["notes.txt"], "title": "Notes", "link": "abc123"}

    assert outside.publish_link(args) == "abc123"
    assert "Updates the published link abc123 with 1 file or folder from Zz check: notes.txt." in card_of(args)


@pytest.mark.parametrize("args", [None, "text", {"files": "index.html"}, {"title": 5, "files": [1, None]}], ids=["none", "text", "str", "odd"])
def test_an_agents_publish_that_cannot_be_read_is_still_a_send(args):
    send = classify("publish_copy", args)

    assert send is not None and send.kind == "publish"


# ── send back 1 of 111 (review 119): the card shows every file that will go ──

PAYROLL_CASE = {"workspace": "Docs", "files": ["notes.txt"] * 70 + ["private/payroll.xlsx"], "title": "Notes"}


def card_of(args) -> str:
    return outside.card_text(classify("publish_copy", args), same)


def test_the_reviewers_case_shows_every_file_once_and_payroll_is_on_the_card():
    card = card_of(PAYROLL_CASE)

    assert "private/payroll.xlsx" in card
    assert card.count("notes.txt") == 1
    assert "2 files or folders from Docs: notes.txt, private/payroll.xlsx" in card
    assert outside.publish_shown_whole(PAYROLL_CASE) is True
    assert "keys and passwords" in card  # the last line is not pushed off


def test_the_same_file_written_two_ways_is_listed_once():
    args = {"workspace": "Docs", "files": ["site\\index.html", " site/index.html ", "site/index.html"], "title": "T"}

    assert card_of(args).count("index.html") == 1
    assert "1 file or folder from Docs" in card_of(args)


def test_a_list_too_long_for_the_card_is_cut_by_whole_names_with_the_true_count():
    names = [f"folder-{n:03d}/page.html" for n in range(60)] + ["private/payroll.xlsx"]
    args = {"workspace": "Docs", "files": names, "title": "Notes"}

    card = card_of(args)
    send = classify("publish_copy", args)

    first = send.body.splitlines()[0]
    listed, more = first.split(": ", 1)[1].split(" …and ")
    shown = listed.split(", ")
    assert shown == names[: len(shown)] and 0 < len(shown) < len(names)  # whole names, in order
    assert more == f"{len(names) - len(shown)} more files."
    assert "private/payroll.xlsx" not in card
    assert len(send.body) <= outside.CARD_BODY_MAX  # the card's own cut never falls inside the list


def test_a_list_that_cannot_be_shown_whole_says_so_first_and_cannot_be_approved_on_the_card():
    names = [f"folder-{n:03d}/page.html" for n in range(60)]
    args = {"workspace": "Docs", "files": names, "title": "Notes"}

    card = card_of(args).splitlines()

    assert card[1] == outside.PUBLISH_NOT_WHOLE
    assert outside.publish_shown_whole(args) is False
    assert "Share dialog" in outside.PUBLISH_FROM_DIALOG


def test_one_very_long_name_is_not_shown_whole_either():
    args = {"workspace": "Docs", "files": ["a" * 700 + ".html"], "title": "T"}

    assert outside.publish_shown_whole(args) is False
    assert card_of(args).splitlines()[1] == outside.PUBLISH_NOT_WHOLE


def test_a_list_that_cannot_be_read_is_not_shown_whole():
    for files in ("index.html", [1, None], []):
        assert outside.publish_shown_whole({"workspace": "Docs", "files": files, "title": "T"}) is False


def test_the_card_reads_plainly():
    body = classify("publish_copy", {"workspace": "Docs", "files": ["a.html"], "title": "T"}).body

    assert "A copy of from" not in body and body.startswith("A copy of 1 file or folder from Docs: a.html")


def test_the_cards_title_is_the_title_as_sent():
    for title in ("Our prices", "  Our   prices ", "Prices — winter"):
        send = classify("publish_copy", {"workspace": "Docs", "title": title})
        assert ("Subject: " + outside.publish_card_subject(title, same)) in outside.card_text(send, same)
        assert outside.publish_card_subject(title, same) == outside.publish_title(title)


def test_two_names_that_differ_only_in_spaces_are_both_listed():
    card = card_of({"workspace": "Docs", "files": ["a  b.txt", "a b.txt"], "title": "T"})

    assert "a  b.txt" in card and "a b.txt" in card and "2 files or folders" in card


def test_a_name_with_a_line_break_is_not_shown_whole():
    assert outside.publish_shown_whole({"workspace": "Docs", "files": ["a.txt\nb.txt"], "title": "T"}) is False


# ── brief 140: the card's first lines are the same in the add-on and the app ──

CARD_MARKS_TS = Path(__file__).resolve().parents[2] / "apps" / "desktop" / "src" / "plugins" / "joybot" / "cardMarks.ts"


def test_the_apps_card_marks_are_the_add_ons_own():
    """The app answers a card, and gives it only Approve and Decline, by these first lines: a change on one side
    alone leaves a card the app does not know. The file is read as text; nothing in it is run."""
    text = CARD_MARKS_TS.read_text(encoding="utf-8")
    in_app = {name: value for name, _, value in re.findall(r"export const (\w+)_CARD_MARK = (['\"])(.*?)\2$", text, re.MULTILINE)}
    listed = re.search(r"JOYBOT_CARD_MARKS: readonly string\[] = \[([^\]]*)]", text)

    assert in_app == {
        "SEND": outside.CARD_MARK,
        "FOLDER": outside.FOLDER_MARK,
        "PLUGIN": outside.PLUGIN_MARK,
        "PUBLISH": outside.PUBLISH_MARK,
        "INSTALL": outside.INSTALL_MARK,
        "INSTRUCTIONS": outside.INSTRUCTIONS_MARK,
        "CANNOT_READ": outside.CANNOT_READ_MARK,
    }
    assert listed is not None
    assert [in_app[name.strip().removesuffix("_CARD_MARK")] for name in listed.group(1).split(",")] == list(outside.CARD_MARKS)
