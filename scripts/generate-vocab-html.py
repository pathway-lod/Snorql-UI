#!/usr/bin/env python3
"""Regenerate vocab/index.html from vocab/pmw.ttl.

Follows the W3C "Best Practice Recipes for Publishing RDF Vocabularies"
(https://www.w3.org/TR/swbp-vocab-pub/) simple pattern for a small, single-
file vocabulary: one human-readable HTML page and one machine-readable RDF
document, both served at the same namespace URI via content negotiation
(see httpd-proxy.conf). This script generates the HTML page from the TTL
source so the two never drift apart -- edit vocab/pmw.ttl, then rerun this
script, never hand-edit vocab/index.html directly.

Usage:
    python3 scripts/generate-vocab-html.py
"""
import re
from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF, RDFS
from rdflib.namespace import DCTERMS, FOAF

REPO_ROOT = Path(__file__).resolve().parent.parent
TTL_PATH = REPO_ROOT / "vocab" / "pmw.ttl"
HTML_PATH = REPO_ROOT / "vocab" / "index.html"

PMW = Namespace("http://rdf-plantmetwiki.bioinformatics.nl/vocab/")
VANN = Namespace("http://purl.org/vocab/vann/")


def esc(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def term_row(g, term, kind):
    label = g.value(term, RDFS.label) or ""
    comment = g.value(term, RDFS.comment) or ""
    local_name = str(term).rsplit("/", 1)[-1]
    parent = g.value(term, RDFS.subClassOf)
    parent_html = f'<div class="parent">subClassOf <code>{esc(parent)}</code></div>' if parent else ""
    return f"""
    <tr id="{esc(local_name)}">
      <td><code>pmw:{esc(local_name)}</code></td>
      <td>{kind}</td>
      <td><strong>{esc(label)}</strong><div class="comment">{esc(comment)}</div>{parent_html}</td>
    </tr>"""


PREFIX_RE = re.compile(r"^@prefix\s+(\w*):\s+<([^>]+)>\s*\.", re.MULTILINE)


def main():
    ttl_text = TTL_PATH.read_text()
    g = Graph()
    g.parse(TTL_PATH, format="turtle")

    ontology = PMW[""]
    title = g.value(ontology, DCTERMS.title) or g.value(ontology, RDFS.label)
    description = g.value(ontology, DCTERMS.description) or ""
    version = g.value(ontology, OWL.versionInfo) or ""
    issued = g.value(ontology, DCTERMS.issued) or ""
    modified = g.value(ontology, DCTERMS.modified) or ""
    license_ = g.value(ontology, DCTERMS.license) or ""
    homepage = g.value(ontology, FOAF.homepage) or ""
    prefix = g.value(ontology, VANN.preferredNamespacePrefix) or "pmw"
    namespace_uri = g.value(ontology, VANN.preferredNamespaceUri) or str(PMW)

    creator_node = g.value(ontology, DCTERMS.creator)
    creator = g.value(creator_node, FOAF.name) if creator_node else ""

    classes = sorted(g.subjects(RDF.type, OWL.Class), key=str)
    object_props = sorted(g.subjects(RDF.type, OWL.ObjectProperty), key=str)
    datatype_props = sorted(g.subjects(RDF.type, OWL.DatatypeProperty), key=str)

    prefix_lines = "\n".join(
        f"@prefix {esc(p)}: &lt;{esc(ns)}&gt; ."
        for p, ns in PREFIX_RE.findall(ttl_text)
    )

    rows = []
    for c in classes:
        rows.append(term_row(g, c, "Class"))
    for p in object_props:
        rows.append(term_row(g, p, "Object property"))
    for p in datatype_props:
        rows.append(term_row(g, p, "Datatype property"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<style>
  body {{ font-family: -apple-system, Helvetica, Arial, sans-serif; max-width: 860px;
         margin: 2rem auto; padding: 0 1rem; color: #222; line-height: 1.5; }}
  h1 {{ margin-bottom: 0.2rem; }}
  .meta {{ color: #555; font-size: 0.95rem; margin-bottom: 1.5rem; }}
  .meta dt {{ font-weight: 600; float: left; width: 9rem; clear: left; }}
  .meta dd {{ margin-left: 9rem; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 1.5rem; }}
  th, td {{ border-bottom: 1px solid #ddd; padding: 0.6rem 0.8rem; text-align: left;
            vertical-align: top; }}
  th {{ background: #f6f6f6; }}
  code {{ background: #f2f2f2; padding: 0.1rem 0.3rem; border-radius: 3px; }}
  .comment {{ color: #444; margin-top: 0.3rem; }}
  .parent {{ color: #777; font-size: 0.85rem; margin-top: 0.3rem; }}
  pre.prefixes {{ background: #f6f6f6; padding: 0.8rem 1rem; border-radius: 4px;
                  font-size: 0.85rem; overflow-x: auto; }}
  footer {{ margin-top: 2.5rem; color: #777; font-size: 0.85rem; }}
  a {{ color: #1a6b3c; }}
</style>
</head>
<body>
<h1>{esc(title)}</h1>
<p>{esc(description)}</p>
<dl class="meta">
  <dt>Namespace</dt><dd><code>{esc(namespace_uri)}</code> (preferred prefix: <code>{esc(prefix)}</code>)</dd>
  <dt>Version</dt><dd>{esc(version)}</dd>
  <dt>Issued / modified</dt><dd>{esc(issued)} / {esc(modified)}</dd>
  <dt>Creator</dt><dd>{esc(creator)}</dd>
  <dt>License</dt><dd><a href="{esc(license_)}">{esc(license_)}</a></dd>
  <dt>Homepage</dt><dd><a href="{esc(homepage)}">{esc(homepage)}</a></dd>
  <dt>RDF source</dt><dd><a href="pmw.ttl">pmw.ttl</a> (also served at this same URL for RDF-aware clients, via content negotiation)</dd>
</dl>
<h2>Namespaces</h2>
<pre class="prefixes">{prefix_lines}</pre>
<h2>Terms</h2>
<table>
  <thead><tr><th>Term</th><th>Type</th><th>Definition</th></tr></thead>
  <tbody>{"".join(rows)}
  </tbody>
</table>
<footer>
  Generated from <code>vocab/pmw.ttl</code> by
  <code>scripts/generate-vocab-html.py</code> &mdash; do not edit this file by hand.
  Published following the W3C
  <a href="https://www.w3.org/TR/swbp-vocab-pub/">Best Practice Recipes for Publishing RDF Vocabularies</a>.
</footer>
</body>
</html>
"""
    HTML_PATH.write_text(html)
    print(f"Wrote {HTML_PATH} ({len(rows)} terms)")


if __name__ == "__main__":
    main()
