"""Normalize HTML and split Markdown, keeping a source line with every passage."""
import re

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

from .config import CHUNK_WORDS, OVERLAP_WORDS

FENCE = re.compile(r"(^```[^\n]*\n.*?^```[ \t]*$)", re.M | re.S)


def clean(article):
    soup = BeautifulSoup(article["body"], "html.parser")
    for tag in soup.select("script,style,nav,footer,aside,iframe,form,img,hr,.ad,.ads,.advertisement,"
                           ".article-votes,.article-footer,.breadcrumbs,[role=navigation]"):
        tag.decompose()
    # Zendesk represents short tips and notes as single-column tables.
    for table in soup.select("table"):
        rows = table.select("tr")
        if rows and all(len(row.select("td, th")) == 1 for row in rows):
            for row in rows:
                row.find(["td", "th"]).unwrap()
                row.name = "div"
            table.name = "div"
    for tag in soup.select("p, h2, h3, h4"):
        line = tag.get_text(" ", strip=True).lower()
        if line.startswith(("was this article helpful?", "optisigns is the leader in",
                            "if you have any additional questions", "that’s all!", "that's all!", "that's it!")):
            tag.decompose()
    for toc in soup.find_all(["ol", "ul"]):
        if toc.parent is None:
            continue
        links = toc.select("a[href]")
        if len(links) > 1 and all(a["href"].startswith("#") for a in links):
            label = toc.find_previous_sibling()
            if label and label.get_text(strip=True).lower() == "in this article:":
                label.decompose()
            toc.decompose()
    md = MarkdownConverter(heading_style="ATX", bullets="-", autolinks=False).convert_soup(soup)
    # Normalize blank lines only in prose, never inside a code sample.
    parts = FENCE.split(md)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"\n(?:[ \t]*\n)+", "\n\n", parts[i].replace("\xa0", " "))
    body = "".join(parts).strip()
    if not body:
        raise ValueError(f"Empty Markdown for article {article['id']}")
    title = " ".join(article["title"].split())
    return f"# {title}\nArticle URL: {article['html_url']}\n\n{body}\n"


def words(text):
    return len(text.split())


def paragraphs(body):
    for part in FENCE.split(body):
        if part.startswith("```"):
            yield part
        else:
            for paragraph in re.split(r"\n\n|\n(?=- )", part.strip()):
                if paragraph.strip():
                    yield paragraph.strip()


def blocks(body, capacity):
    """Prefer intact sections, then paragraphs. Keep oversized code in closed fences."""
    section = []
    for paragraph in paragraphs(body):
        if paragraph.startswith("## ") and section:
            yield from fit_section(section, capacity)
            section = []
        section.append(paragraph)
    yield from fit_section(section, capacity)


def fit_section(section, capacity):
    text = "\n\n".join(section)
    if words(text) <= capacity:
        yield text
        return
    heading = ""
    for paragraph in section:
        if paragraph.startswith("#") or paragraph in ("**NOTE**", "**TIP**"):
            if words(heading + paragraph) <= capacity:
                heading += paragraph + "\n\n"
                continue
        if heading and words(heading + paragraph) > capacity:
            yield heading.strip()
            heading = ""
        yield from fit_paragraph(heading + paragraph, capacity)
        heading = ""
    if heading:
        yield heading.strip()


def fit_paragraph(paragraph, capacity):
    if words(paragraph) <= capacity:
        yield paragraph
        return
    code = paragraph.startswith("```")
    prefix = paragraph.split("\n", 1)[0] + "\n" if code else ""
    suffix = "\n```" if code else ""
    content = paragraph[len(prefix):-3] if code else paragraph
    budget = capacity - words(prefix) - words(suffix)
    if budget < 1:
        raise ValueError("Chunk limit too small for code fence")
    tokens = list(re.finditer(r"\S+", content))
    for start in range(0, len(tokens), budget):
        first = tokens[start].start() if start else 0
        end = tokens[start + budget].start() if start + budget < len(tokens) else len(content)
        yield prefix + content[first:end].rstrip() + suffix


def split_article(markdown, limit=CHUNK_WORDS, overlap=OVERLAP_WORDS):
    header, _, body = markdown.strip().partition("\n\n")
    capacity = limit - words(header)
    if not body or not 0 <= overlap < capacity:
        raise ValueError("Missing body or insufficient room after the article header")
    current, chunks = [], []
    for block in blocks(body, capacity):
        if sum(map(words, current)) + words(block) > capacity:
            chunks.append("\n\n".join([header, *current]))
            budget = min(overlap, capacity - words(block))
            tail = []
            for item in reversed(list(paragraphs("\n\n".join(current)))):
                if words(item) > budget:
                    break
                tail.append(item)
                budget -= words(item)
            current = tail[::-1]
        current.append(block)
    chunks.append("\n\n".join([header, *current]))
    return chunks
