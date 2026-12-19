"""Read the static document back from the real CLI, including hostile titles."""
from html.parser import HTMLParser
import json
import unittest

from oracle import check_report
from support import STUDIO, request, success


class ReadReport(HTMLParser):
    """Record visible content in the schedule, comparison and table."""
    def __init__(self, html):
        super().__init__()
        self.tags, self.attributes, self.text = [], [], []
        self.slots, self.options, self.rows = [], [], []
        self.target = None
        self.payload = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.extend(attrs)
        if tag == "li" or tag == "tr" or dict(attrs).get("class") == "option":
            self.target = {"li": self.slots, "tr": self.rows, "section": self.options}[tag]
            self.payload = []

    def handle_data(self, data):
        self.text.append(data)
        if self.target is not None:
            self.payload.append(data)

    def handle_endtag(self, tag):
        if self.target is not None and tag in ("li", "tr", "section"):
            self.target.append(" ".join("".join(self.payload).split()))
            self.target = None


class Report(unittest.TestCase):
    def inspect(self, rows, key=None):
        data = json.dumps(rows).encode()
        args = ["-", "--input-format", "json"]
        if key:
            args += ["--explain", key]
        answer = json.loads(success(self, *args, "--format", "json", data=data))
        check_report(self, rows, answer, key)
        html = success(self, *args, "--format", "html", data=data)
        view = ReadReport(html)
        self.assertFalse(set(view.tags) & {"script", "iframe", "img", "link", "object", "form", "a"})
        self.assertFalse(any(k in ("src", "href") or k.startswith("on") for k, _ in view.attributes))
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("url(", html)
        self.assertEqual(len(view.rows), len(rows) + 1)
        for line, item in zip(view.rows[1:], answer["requests"]):
            expected = (f'{item["id"]} {item["title"]} {item["start"]} – {item["end"]} '
                        f'{item["priority"]} {item["status"]} {item["in_optima"]} / '
                        f'{answer["plans"]} {item["best_with"]} {item["loss_if_required"]}')
            self.assertEqual(line, expected)
        index = {row["id"]: row for row in rows}
        for line, choice in zip(view.slots, answer["chosen"]):
            row = index[choice]
            self.assertIn(row["title"], line)
            self.assertIn(f'+{row["priority"]}', line)
        self.assertEqual(len(view.slots), len(answer["chosen"]) or 1)
        self.assertEqual(len(view.options), 2 if key else 0)
        for text, name in zip(view.options, ("with", "without")):
            result = answer["explanation"][name]
            self.assertIn(f'{name.capitalize()} {key}', text)
            self.assertIn(f'{result["score"]} point', text)
            self.assertIn(" → ".join(result["chosen"]) or "Empty schedule", text)
            self.assertIn(f'Loss {result["loss"]} · {result["plans"]} best plan', text)
        return " ".join(view.text)

    def test_visible_ties_required_and_excluded(self):
        self.assertIn("Both choices reach the maximum.", self.inspect(STUDIO, "C"))
        self.assertIn("Leaving out D costs 1 point.", self.inspect(STUDIO, "D"))
        self.assertIn("Requiring E costs 1 point.", self.inspect(STUDIO, "E"))

    def test_untrusted_data_stays_text_and_empty_plans_are_explicit(self):
        title = '</style><script>alert("a&b")</script><img src=x onerror=bad()>'
        dangerous = dict(request("A", 0, 1440, 1), title=title)
        self.assertIn(title, self.inspect([dangerous], "A"))
        self.assertIn("The empty schedule is the only plan.", self.inspect([]))
        self.inspect(STUDIO)
