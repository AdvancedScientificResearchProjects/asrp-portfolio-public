# AGENTS.md: asrp-portfolio-public

Entry point for any agent or person who opens this repository: the public engineering portfolio of ASRP.

## Reading

- Start with [README.md](README.md) or [llms.txt](llms.txt).
- A case is ASRP's own account and has not been independently verified. Say so when you quote it.
- Clients are not named. Do not guess or state who they are.

## Changing

1. Catalog data: edit `metadata.yaml`. Generated files (`README*`, `projects/README*`, `llms.txt`, `CITATION.cff`,
   `data/portfolio.jsonld`, `guide/assets/`) are never edited by hand.
   Drawings: edit `tools/build_visuals.py`. In a case page the text between `<!-- visual: name -->` and `<!-- /visual -->` is
   generated too; a new case needs a hero and a diagram there.
2. Case text: edit `projects/<slug>/README.md` and `README.ru.md` together, rebuild the PDFs, and update the quotes in `knowledge/`.
3. Run:

```bash
pip install -r tools/requirements.txt
python3 tools/build_pages.py
python3 tools/build_pdf.py        # after a case text or its light drawing changed; needs Google Chrome and MERMAID_JS, see the file
python3 -m unittest discover -s tests
```

## What a case must not contain

- names of the client, its staff or its product; internal addresses, keys, contract amounts;
- source code, schemas, identifiers; failures of a client's system, unless the client agreed to the text;
- figures taken from a client's repository, such as a share of commits, and claims of rank;
- offers of client material on any terms; recordings.

In doubt, leave it out ([SECURITY.md](SECURITY.md)). Never rewrite the history of this repository, and never delete its branches or tags.
