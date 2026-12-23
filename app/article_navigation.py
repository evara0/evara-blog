"""Extract static HTML headings without rewriting document scripts."""
from html.parser import HTMLParser
import re


class Headings(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.lines = source.splitlines(keepends=True)
        self.offsets = [0]
        for line in self.lines:
            self.offsets.append(self.offsets[-1] + len(line))
        self.entries = []
        self.current = None
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(value for name, value in attrs if name == 'id' and value)
        if re.fullmatch(r'h[1-6]', tag) and self.current is None:
            line, column = self.getpos()
            self.current = [self.offsets[line - 1] + column, int(tag[1]), []]

    def handle_data(self, data):
        if self.current is not None:
            self.current[2].append(data)

    def handle_endtag(self, tag):
        if self.current is not None and tag == f'h{self.current[1]}':
            position, level, parts = self.current
            label = ' '.join(''.join(parts).split())
            if label:
                self.entries.append((position, level, label))
            self.current = None


def prepare_html_navigation(source):
    parser = Headings(source)
    parser.feed(source)
    toc, insertions = [], []
    for index, (position, level, label) in enumerate(parser.entries, 1):
        anchor = f'evara-reader-section-{index}'
        while anchor in parser.ids:
            anchor += '-x'
        parser.ids.add(anchor)
        toc.append({'id': anchor, 'level': level, 'label': label})
        insertions.append((position, f'<span id="{anchor}"></span>'))
    for position, markup in reversed(insertions):
        source = source[:position] + markup + source[position:]
    return source, toc
